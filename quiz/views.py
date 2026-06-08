import random
from django.shortcuts import render, redirect
from .models import Question, Choice, QuizHistory, WrongQuestion

def quiz_view(request):
    if not request.user.is_authenticated:
        return render(request, 'quiz/quiz.html', {'error': '請先登入管理員帳號再進行測驗'})

    user = request.user

    if request.GET.get('reset') == '1':
        request.session['quiz_q_ids'] = []
        request.session['quiz_submitted'] = False
        request.session['user_answers'] = {}
        return redirect('quiz')

    if request.method == 'POST' and 'start_quiz' in request.POST:
        num_questions = int(request.POST.get('num_questions', 5)) 
        
        wrong_q_ids = list(WrongQuestion.objects.filter(user=user).values_list('question_id', flat=True))
        chosen_questions = []
        
        if wrong_q_ids:
            random.shuffle(wrong_q_ids)
            chosen_questions = list(Question.objects.filter(id__in=wrong_q_ids[:num_questions]))
        
        current_count = len(chosen_questions)
        if current_count < num_questions:
            needed = num_questions - current_count
            already_chosen_ids = [q.id for q in chosen_questions]
            remaining_pool = list(Question.objects.exclude(id__in=already_chosen_ids))
            random.shuffle(remaining_pool)
            chosen_questions.extend(remaining_pool[:needed])

        chosen_ids = [q.id for q in chosen_questions]

        group_names = set(q.group_name for q in chosen_questions if q.group_name)

        if group_names:

            siblings = Question.objects.filter(group_name__in=group_names).exclude(id__in=chosen_ids)
            chosen_questions.extend(list(siblings))

        sort_list = []
        for q in chosen_questions:
            if q.group_name:
                sort_key = f"1_group_{q.group_name}_{q.id}"
            else:
                sort_key = f"2_rand_{random.random()}"
            sort_list.append((sort_key, q))

        sort_list.sort(key=lambda x: x[0])
        chosen_questions = [item[1] for item in sort_list]

        request.session['quiz_q_ids'] = [q.id for q in chosen_questions]
        request.session['quiz_submitted'] = False
        request.session['user_answers'] = {}
        
        for q in chosen_questions:
            choices = list(q.choices.all())
            random.shuffle(choices)
            request.session[f'q_choices_{q.id}'] = [c.id for c in choices]

        return redirect('quiz')

    elif request.method == 'POST' and 'submit_quiz' in request.POST:
        q_ids = request.session.get('quiz_q_ids', [])
        questions = Question.objects.filter(id__in=q_ids)
        
        score = 0
        total = len(q_ids)
        user_answers = {} 

        for q in questions:
            ans_id = request.POST.get(f'question_{q.id}')
            user_answers[str(q.id)] = int(ans_id) if ans_id else None
            
            if ans_id:
                try:
                    choice = q.choices.get(id=ans_id)
                    if choice.is_correct:
                        score += 1
                        WrongQuestion.objects.filter(user=user, question=q).delete()
                    else:
                        wq, created = WrongQuestion.objects.get_or_create(user=user, question=q)
                        if not created:
                            wq.wrong_count += 1
                            wq.save()
                except Choice.DoesNotExist:
                    pass
            else:
                wq, created = WrongQuestion.objects.get_or_create(user=user, question=q)
                if not created:
                    wq.wrong_count += 1
                    wq.save()

        if total > 0:
            QuizHistory.objects.create(user=user, score=score, total=total)

        request.session['quiz_submitted'] = True
        request.session['user_answers'] = user_answers
        request.session['last_score'] = score
        request.session['last_total'] = total
        return redirect('quiz')

    else:
        q_ids = request.session.get('quiz_q_ids', [])
        submitted = request.session.get('quiz_submitted', False)
        
        if not q_ids:
            wrong_count = WrongQuestion.objects.filter(user=user).count()
            history = QuizHistory.objects.filter(user=user).order_by('-created_at')[:5]
            return render(request, 'quiz/quiz.html', {
                'show_setup': True, 
                'wrong_count': wrong_count,
                'history': history
            })

        db_questions = {q.id: q for q in Question.objects.filter(id__in=q_ids)}
        questions_list = [db_questions[qid] for qid in q_ids if qid in db_questions]

        quiz_data = []
        user_answers = request.session.get('user_answers', {})
        
        for q in questions_list:
            choice_ids = request.session.get(f'q_choices_{q.id}', [])
            db_choices = {c.id: c for c in q.choices.all()}
            ordered_choices = [db_choices[cid] for cid in choice_ids if cid in db_choices]
            correct_choice = q.choices.filter(is_correct=True).first()
            
            quiz_data.append({
                'question': q,
                'choices': ordered_choices,
                'user_choice_id': user_answers.get(str(q.id)),
                'correct_choice': correct_choice
            })

        return render(request, 'quiz/quiz.html', {
            'show_setup': False,
            'quiz_data': quiz_data,
            'submitted': submitted,
            'score': request.session.get('last_score', 0),
            'total': request.session.get('last_total', 0),
        })