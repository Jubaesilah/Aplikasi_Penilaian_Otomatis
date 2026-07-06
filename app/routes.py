from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from app.models import User, Student, Exam, ExamKey, Assessment, AssessmentDetail
from app import db
from datetime import datetime

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('main.login'))

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('main.dashboard'))
        else:
            flash('Login gagal. Periksa username dan password.', 'error')
            
    return render_template('auth/login.html')

@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
        
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username sudah digunakan.', 'error')
            return redirect(url_for('main.register'))
            
        new_user = User(full_name=full_name, username=username)
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registrasi berhasil. Silakan login.', 'success')
        return redirect(url_for('main.login'))
        
    return render_template('auth/register.html')

@main_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.login'))

@main_bp.route('/dashboard')
@login_required
def dashboard():
    students_count = Student.query.count()
    exams_count = Exam.query.count()
    assessments_count = Assessment.query.count()
    recent_assessments = Assessment.query.order_by(Assessment.assessment_date.desc()).limit(5).all()
    return render_template('dashboard.html', 
                           students=students_count, 
                           exams=exams_count, 
                           assessments_count=assessments_count,
                           recent_assessments=recent_assessments)

@main_bp.route('/siswa', methods=['GET', 'POST'])
@login_required
def siswa():
    students = Student.query.all()
    return render_template('siswa/index.html', students=students)

@main_bp.route('/ujian', methods=['GET', 'POST'])
@login_required
def ujian():
    exams = Exam.query.all()
    return render_template('ujian/index.html', exams=exams)

@main_bp.route('/ujian/<int:exam_id>/detail')
@login_required
def ujian_detail(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    return render_template('ujian/detail.html', exam=exam)

@main_bp.route('/penilaian', methods=['GET', 'POST'])
@login_required
def penilaian():
    return render_template('penilaian/index.html')

@main_bp.route('/penilaian/<int:assessment_id>/hasil')
@login_required
def penilaian_hasil(assessment_id):
    assessment = Assessment.query.get_or_404(assessment_id)
    return render_template('penilaian/hasil.html', assessment=assessment)

@main_bp.route('/laporan')
@login_required
def laporan():
    assessments = Assessment.query.all()
    return render_template('laporan/index.html', assessments=assessments)


# ==========================================
# JSON API ENDPOINTS (CRUD)
# ==========================================

# 1. API Kelola Siswa
@main_bp.route('/api/siswa', methods=['GET'])
@login_required
def api_get_siswa():
    students = Student.query.all()
    data = [{
        'student_id': s.student_id,
        'nis': s.nis,
        'student_name': s.student_name,
        'grade': s.grade
    } for s in students]
    return jsonify({'status': 'success', 'data': data})

@main_bp.route('/api/siswa', methods=['POST'])
@login_required
def api_create_siswa():
    data = request.get_json() or {}
    if not data.get('nis') or not data.get('student_name') or not data.get('grade'):
        return jsonify({'status': 'error', 'message': 'NIS, Nama Siswa, dan Kelas harus diisi'}), 400
        
    if Student.query.filter_by(nis=data['nis']).first():
        return jsonify({'status': 'error', 'message': 'NIS sudah terdaftar'}), 400
        
    student = Student(
        nis=data['nis'],
        student_name=data['student_name'],
        grade=data['grade']
    )
    db.session.add(student)
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': 'Data siswa berhasil ditambahkan',
        'data': {
            'student_id': student.student_id,
            'nis': student.nis,
            'student_name': student.student_name,
            'grade': student.grade
        }
    }), 201

@main_bp.route('/api/siswa/<int:student_id>', methods=['PUT'])
@login_required
def api_update_siswa(student_id):
    student = Student.query.get_or_404(student_id)
    data = request.get_json() or {}
    
    if 'nis' in data:
        existing = Student.query.filter_by(nis=data['nis']).first()
        if existing and existing.student_id != student_id:
            return jsonify({'status': 'error', 'message': 'NIS sudah digunakan oleh siswa lain'}), 400
        student.nis = data['nis']
        
    if 'student_name' in data:
        student.student_name = data['student_name']
    if 'grade' in data:
        student.grade = data['grade']
        
    db.session.commit()
    return jsonify({
        'status': 'success',
        'message': 'Data siswa berhasil diperbarui',
        'data': {
            'student_id': student.student_id,
            'nis': student.nis,
            'student_name': student.student_name,
            'grade': student.grade
        }
    })

@main_bp.route('/api/siswa/<int:student_id>', methods=['DELETE'])
@login_required
def api_delete_siswa(student_id):
    student = Student.query.get_or_404(student_id)
    db.session.delete(student)
    db.session.commit()
    return jsonify({'status': 'success', 'message': 'Data siswa berhasil dihapus'})


# 2. API Kelola Kunci Jawaban / Ujian
@main_bp.route('/api/ujian', methods=['GET'])
@login_required
def api_get_ujian():
    exams = Exam.query.all()
    data = [{
        'exam_id': e.exam_id,
        'subject': e.subject,
        'grade': e.grade,
        'total_questions': e.total_questions,
        'exam_date': e.exam_date.strftime('%Y-%m-%d')
    } for e in exams]
    return jsonify({'status': 'success', 'data': data})

@main_bp.route('/api/ujian', methods=['POST'])
@login_required
def api_create_ujian():
    data = request.get_json() or {}
    if not data.get('subject') or not data.get('grade') or not data.get('total_questions'):
        return jsonify({'status': 'error', 'message': 'Mata Pelajaran, Kelas, dan Total Soal harus diisi'}), 400
        
    exam_date = datetime.today().date()
    if data.get('exam_date'):
        try:
            exam_date = datetime.strptime(data['exam_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'status': 'error', 'message': 'Format tanggal salah. Gunakan YYYY-MM-DD'}), 400

    exam = Exam(
        subject=data['subject'],
        grade=data['grade'],
        total_questions=int(data['total_questions']),
        exam_date=exam_date
    )
    db.session.add(exam)
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': 'Ujian berhasil dibuat',
        'data': {
            'exam_id': exam.exam_id,
            'subject': exam.subject,
            'grade': exam.grade,
            'total_questions': exam.total_questions,
            'exam_date': exam.exam_date.strftime('%Y-%m-%d')
        }
    }), 201

@main_bp.route('/api/ujian/<int:exam_id>', methods=['PUT'])
@login_required
def api_update_ujian(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    data = request.get_json() or {}
    
    if 'subject' in data:
        exam.subject = data['subject']
    if 'grade' in data:
        exam.grade = data['grade']
    if 'total_questions' in data:
        exam.total_questions = int(data['total_questions'])
    if 'exam_date' in data:
        try:
            exam.exam_date = datetime.strptime(data['exam_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'status': 'error', 'message': 'Format tanggal salah. Gunakan YYYY-MM-DD'}), 400
            
    db.session.commit()
    return jsonify({
        'status': 'success',
        'message': 'Data ujian berhasil diperbarui',
        'data': {
            'exam_id': exam.exam_id,
            'subject': exam.subject,
            'grade': exam.grade,
            'total_questions': exam.total_questions,
            'exam_date': exam.exam_date.strftime('%Y-%m-%d')
        }
    })

@main_bp.route('/api/ujian/<int:exam_id>', methods=['DELETE'])
@login_required
def api_delete_ujian(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    db.session.delete(exam)
    db.session.commit()
    return jsonify({'status': 'success', 'message': 'Ujian berhasil dihapus'})


# 3. API Kunci Jawaban Soal Detail
@main_bp.route('/api/ujian/<int:exam_id>/kunci', methods=['GET'])
@login_required
def api_get_kunci(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    data = [{
        'key_id': k.key_id,
        'question_number': k.question_number,
        'question_type': k.question_type,
        'correct_answer': k.correct_answer
    } for k in exam.keys]
    return jsonify({'status': 'success', 'data': data})

@main_bp.route('/api/ujian/<int:exam_id>/kunci', methods=['POST'])
@login_required
def api_create_kunci(exam_id):
    exam = Exam.query.get_or_404(exam_id)
    data = request.get_json() or {}
    if not data.get('question_number') or not data.get('question_type') or not data.get('correct_answer'):
        return jsonify({'status': 'error', 'message': 'Nomor Soal, Jenis Soal, dan Kunci Jawaban harus diisi'}), 400
        
    # Periksa apakah nomor soal sudah ada
    existing = ExamKey.query.filter_by(exam_id=exam_id, question_number=int(data['question_number'])).first()
    if existing:
        return jsonify({'status': 'error', 'message': f'Kunci untuk soal nomor {data["question_number"]} sudah ada'}), 400
        
    key = ExamKey(
        exam_id=exam_id,
        question_number=int(data['question_number']),
        question_type=data['question_type'],
        correct_answer=data['correct_answer']
    )
    db.session.add(key)
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': 'Kunci jawaban berhasil ditambahkan',
        'data': {
            'key_id': key.key_id,
            'question_number': key.question_number,
            'question_type': key.question_type,
            'correct_answer': key.correct_answer
        }
    }), 201

@main_bp.route('/api/kunci/<int:key_id>', methods=['PUT'])
@login_required
def api_update_kunci(key_id):
    key = ExamKey.query.get_or_404(key_id)
    data = request.get_json() or {}
    
    if 'question_number' in data:
        existing = ExamKey.query.filter_by(exam_id=key.exam_id, question_number=int(data['question_number'])).first()
        if existing and existing.key_id != key_id:
            return jsonify({'status': 'error', 'message': f'Kunci untuk soal nomor {data["question_number"]} sudah ada'}), 400
        key.question_number = int(data['question_number'])
        
    if 'question_type' in data:
        key.question_type = data['question_type']
    if 'correct_answer' in data:
        key.correct_answer = data['correct_answer']
        
    db.session.commit()
    return jsonify({
        'status': 'success',
        'message': 'Kunci jawaban berhasil diperbarui',
        'data': {
            'key_id': key.key_id,
            'question_number': key.question_number,
            'question_type': key.question_type,
            'correct_answer': key.correct_answer
        }
    })

@main_bp.route('/api/kunci/<int:key_id>', methods=['DELETE'])
@login_required
def api_delete_kunci(key_id):
    key = ExamKey.query.get_or_404(key_id)
    db.session.delete(key)
    db.session.commit()
    return jsonify({'status': 'success', 'message': 'Kunci jawaban berhasil dihapus'})


# 4. API Proses Penilaian LJK
@main_bp.route('/api/penilaian', methods=['POST'])
@login_required
def api_create_penilaian():
    import random
    
    student_id = request.form.get('student_id')
    exam_id = request.form.get('exam_id')
    
    if not student_id or not exam_id:
        data = request.get_json() or {}
        student_id = data.get('student_id')
        exam_id = data.get('exam_id')
        
    if not student_id or not exam_id:
        return jsonify({'status': 'error', 'message': 'Siswa dan Ujian harus dipilih'}), 400
        
    student = Student.query.get_or_404(int(student_id))
    exam = Exam.query.get_or_404(int(exam_id))
    
    keys = exam.keys
    if not keys:
        return jsonify({'status': 'error', 'message': 'Ujian yang dipilih belum memiliki kunci jawaban'}), 400
        
    total_correct = 0
    total_incorrect = 0
    details_to_save = []
    
    for key in keys:
        # Mock grading: 80% chance correct
        is_correct = random.random() < 0.8
        
        if is_correct:
            ocr_answer = key.correct_answer
            total_correct += 1
        else:
            total_incorrect += 1
            if key.question_type == 'Pilihan Ganda':
                options = ['A', 'B', 'C', 'D', 'E']
                if key.correct_answer in options:
                    options.remove(key.correct_answer)
                ocr_answer = random.choice(options)
            else:
                ocr_answer = "Jawaban salah (Mock)"
                
        detail = AssessmentDetail(
            question_number=key.question_number,
            ocr_answer=ocr_answer,
            is_correct=is_correct
        )
        details_to_save.append(detail)
        
    final_score = (total_correct / len(keys)) * 100
    
    assessment = Assessment(
        student_id=student.student_id,
        exam_id=exam.exam_id,
        user_id=current_user.user_id,
        total_correct=total_correct,
        total_incorrect=total_incorrect,
        final_score=round(final_score, 2),
        answer_image_path="mock_image_ljk.png"
    )
    
    db.session.add(assessment)
    db.session.flush()
    
    for detail in details_to_save:
        detail.assessment_id = assessment.assessment_id
        db.session.add(detail)
        
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': 'Penilaian berhasil diproses',
        'assessment_id': assessment.assessment_id
    }), 201


