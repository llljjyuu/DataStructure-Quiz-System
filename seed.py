import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'DataStructureQuiz.settings') # 請將這裡改成您的專案設定資料夾名稱
django.setup()

from myapp.models import Question # 請確認您的 Model 名稱

def run_seed():
    data = [
        {"text": "資料結構中，Stack的特性是？", "answer": "後進先出"},
        {"text": "陣列的索引從多少開始？", "answer": "0"}
    ]
    for item in data:
        Question.objects.create(question_text=item['text'], answer=item['answer'])
    print("題庫匯入成功！")

if __name__ == "__main__":
    run_seed()