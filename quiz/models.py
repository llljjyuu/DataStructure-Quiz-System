from django.db import models
from django.contrib.auth.models import User  # 👈 引入 Django 內建的使用者系統

class Question(models.Model):
    text = models.TextField("題目內容")
    image = models.ImageField("題目附圖", upload_to='question_images/', blank=True, null=True)
    group_name = models.CharField("題組標籤", max_length=50, blank=True, null=True, help_text="若為連題，請為這幾題輸入相同的代號（如 G1），系統會將它們綁定一起抽出並排在一起。")
    DIFFICULTY_CHOICES = [
        ('easy', '易'),
        ('medium', '中'),
        ('hard', '難'),
    ]
    difficulty = models.CharField("難易度", max_length=10, choices=DIFFICULTY_CHOICES, default='medium')

    def __str__(self):
        return self.text

class Choice(models.Model):
    question = models.ForeignKey(Question, related_name='choices', on_delete=models.CASCADE)
    text = models.CharField("選項內容", max_length=255)
    is_correct = models.BooleanField("是否為正確答案", default=False)

    def __str__(self):
        return f"{self.question.text} - {self.text}"

class QuizHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="學生")
    score = models.IntegerField("得分")
    total = models.IntegerField("總題數")
    created_at = models.DateTimeField("測驗時間", auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.score}/{self.total} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"

class WrongQuestion(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="學生")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, verbose_name="錯題")
    wrong_count = models.IntegerField("答錯次數", default=1)
    updated_at = models.DateTimeField("最後答錯時間", auto_now=True)

    def __str__(self):
        return f"{self.user.username} 錯題: {self.question.text[:10]}... (錯 {self.wrong_count} 次)"