from datetime import date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    
    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    
    assessments = db.relationship('Assessment', backref='evaluator', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_id(self):
        return str(self.user_id)

class Student(db.Model):
    __tablename__ = 'student'
    
    student_id = db.Column(db.Integer, primary_key=True)
    nis = db.Column(db.String(20), unique=True, nullable=False)
    student_name = db.Column(db.String(100), nullable=False)
    grade = db.Column(db.String(20), nullable=False)
    
    assessments = db.relationship('Assessment', backref='student', lazy=True)

class Exam(db.Model):
    __tablename__ = 'exam'
    
    exam_id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(100), nullable=False)
    grade = db.Column(db.String(20), nullable=False)
    total_questions = db.Column(db.Integer, nullable=False)
    exam_date = db.Column(db.Date, default=date.today)
    
    keys = db.relationship('ExamKey', backref='exam', lazy=True, 
                            cascade='all, delete-orphan',
                            order_by='ExamKey.question_number')
    assessments = db.relationship('Assessment', backref='exam', lazy=True)

class ExamKey(db.Model):
    __tablename__ = 'exam_key'
    
    key_id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam.exam_id'), nullable=False)
    question_number = db.Column(db.Integer, nullable=False)
    question_type = db.Column(db.String(20), nullable=False) # 'PG' or 'Esai'
    correct_answer = db.Column(db.String(500), nullable=False)

class Assessment(db.Model):
    __tablename__ = 'assessment'
    
    assessment_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.student_id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam.exam_id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    assessment_date = db.Column(db.Date, default=date.today)
    total_correct = db.Column(db.Integer, default=0)
    total_incorrect = db.Column(db.Integer, default=0)
    final_score = db.Column(db.Float, default=0.0)
    answer_image_path = db.Column(db.String(255), nullable=True)
    
    details = db.relationship('AssessmentDetail', backref='assessment', lazy=True, 
                              cascade='all, delete-orphan',
                              order_by='AssessmentDetail.question_number')

class AssessmentDetail(db.Model):
    __tablename__ = 'assessment_detail'
    
    detail_id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessment.assessment_id'), nullable=False)
    question_number = db.Column(db.Integer, nullable=False)
    ocr_answer = db.Column(db.String(500), nullable=True)
    is_correct = db.Column(db.Boolean, default=False)

    @property
    def correct_answer(self):
        for k in self.assessment.exam.keys:
            if k.question_number == self.question_number:
                return k.correct_answer
        return ""
