from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os, json, re, tempfile
from datetime import datetime
from dotenv import load_dotenv
import google.generativeai as genai
import firebase_admin
from firebase_admin import credentials, firestore, auth
import PyPDF2, docx

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, '.env'))
app = Flask(
    __name__,
    static_folder=os.path.join(BASE_DIR, 'static'),
    template_folder=os.path.join(BASE_DIR, 'templates')
)
CORS(app)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

# Firebase
CRED_PATH = os.environ.get('FIREBASE_CRED', 'firebase-credentials.json')
if not os.path.isabs(CRED_PATH):
    CRED_PATH = os.path.join(BASE_DIR, CRED_PATH)
try:
    if os.path.exists(CRED_PATH):
        cred = credentials.Certificate(CRED_PATH)
        firebase_admin.initialize_app(cred)
        db = firestore.client()
        FB = True
        print("Firebase initialized successfully")
    else:
        print("Firebase credentials file not found at:", CRED_PATH)
        db, FB = None, False
except Exception as e:
    print("Firebase initialization failed:", str(e))
    db, FB = None, False

# Gemini
try:
    gemini_key = os.environ.get('GEMINI_API_KEY')
    if gemini_key:
        genai.configure(api_key=gemini_key)
        model = genai.GenerativeModel('gemini-2.5-flash')
        print("Gemini API configured with model: gemini-2.5-flash")
    else:
        print("GEMINI_API_KEY not found")
        model = None
except Exception as e:
    print(f"Gemini configuration failed: {str(e)}")
    model = None

# Helpers
def get_token(req):
    h = req.headers.get('Authorization', '')
    return h[7:] if h.startswith('Bearer ') else None

def verify(token):
    if not FB: return {'uid': 'demo', 'email': 'demo@demo.com'}
    if not token: return None
    try:
        return auth.verify_id_token(token)
    except Exception as e:
        print(f"Token verification failed: {str(e)}")
        return None

def json_safe(value):
    if isinstance(value, dict):
        return {k: json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [json_safe(v) for v in value]
    if isinstance(value, tuple):
        return [json_safe(v) for v in value]
    if isinstance(value, datetime):
        return value.isoformat()
    return value

def extract_text(path, fname):
    ext = fname.rsplit('.', 1)[-1].lower()
    text = ''
    try:
        if ext == 'pdf':
            r = PyPDF2.PdfReader(path)
            for p in r.pages: text += (p.extract_text() or '') + '\n'
        elif ext == 'docx':
            d = docx.Document(path)
            for p in d.paragraphs: text += p.text + '\n'
        elif ext == 'txt':
            text = open(path, encoding='utf-8', errors='ignore').read()
    except Exception as e:
        text = f'Error: {e}'
    return text.strip()

def generate_mcqs(text, n, subject, diff):
    if not model:
        print("Error: Gemini model not available")
        return []
    if len(text) > 14000: text = text[:14000] + '...'
    prompt = f"""You are an expert exam setter.
Subject: {subject} | Questions: {n} | Difficulty: {diff}

CONTENT:
{text}

Generate exactly {n} MCQs. Return ONLY valid JSON (no markdown):
{{"questions":[{{"id":1,"question":"...","options":{{"A":"...","B":"...","C":"...","D":"..."}},"correct_answer":"A","explanation":"..."}}]}}"""
    try:
        resp = model.generate_content(prompt)
        print(f"Gemini response: {resp.text[:200]}")
        raw = re.sub(r'^```json|^```|```$', '', resp.text.strip()).strip()
        result = json.loads(raw)['questions']
        print(f"Successfully generated {len(result)} MCQs")
        return result
    except Exception as e:
        print(f"MCQ generation error: {str(e)}")
        import traceback
        traceback.print_exc()
        # Try regex extraction
        try:
            m = re.search(r'\{.*\}', resp.text, re.DOTALL)
            if m: 
                result = json.loads(m.group())['questions']
                print(f"Recovered {len(result)} MCQs from regex")
                return result
        except Exception as re_err:
            print(f"Regex extraction also failed: {str(re_err)}")
        return []

# Routes
@app.route('/')
def index(): return send_from_directory(app.template_folder, 'index.html')

@app.route('/api/teacher/create-exam', methods=['POST'])
def create_exam():
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if 'file' not in request.files: return jsonify(error='No file'), 400

    f = request.files['file']
    form = request.form
    subject    = form.get('subject', 'General')
    n_q        = int(form.get('num_questions', 10))
    time_lim   = int(form.get('time_limit', 30))
    diff       = form.get('difficulty', 'medium')
    title      = form.get('title', subject + ' Exam')
    semester   = form.get('semester', '')
    branch     = form.get('branch', '')
    year       = form.get('year', '')

    with tempfile.NamedTemporaryFile(delete=False, suffix='_' + f.filename) as tmp:
        f.save(tmp.name); tpath = tmp.name

    try:
        text = extract_text(tpath, f.filename)
        if len(text) < 80:
            return jsonify(error='File has too little text. Check the file.'), 400

        qs = generate_mcqs(text, n_q, subject, diff)
        if not qs: return jsonify(error='AI could not generate questions. Try again.'), 500

        data = dict(title=title, subject=subject, teacher_uid=user['uid'],
                    teacher_email=user.get('email',''), questions=qs,
                    num_questions=len(qs), time_limit=time_lim, difficulty=diff,
                    target_semester=semester, target_branch=branch, target_year=year,
                    created_at=datetime.now().isoformat(), is_active=True,
                    source_file=f.filename)

        if FB:
            ref = db.collection('exams').add(data)
            data['id'] = ref[1].id
        else:
            data['id'] = 'demo_' + datetime.now().strftime('%H%M%S')

        return jsonify(success=True, exam=data)
    finally:
        os.unlink(tpath)

@app.route('/api/teacher/exams', methods=['GET'])
def teacher_exams():
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if not FB: return jsonify(exams=[])

    exams = []
    for doc in db.collection('exams').where('teacher_uid','==',user['uid']).stream():
        d = doc.to_dict(); d['id'] = doc.id
        subs = list(db.collection('submissions').where('exam_id','==',doc.id).stream())
        sl = [s.to_dict() for s in subs]
        d['total_submissions'] = len(sl)
        d['avg_score'] = round(sum(s.get('score_percent',0) for s in sl)/len(sl),1) if sl else 0
        d['recent_submissions'] = sorted(sl, key=lambda x: x.get('submitted_at',''), reverse=True)[:5]
        exams.append(d)

    return jsonify(exams=sorted(exams, key=lambda x:x.get('created_at',''), reverse=True))

@app.route('/api/teacher/exam/<eid>/submissions', methods=['GET'])
def exam_submissions(eid):
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if not FB: return jsonify(submissions=[])

    subs = []
    for doc in db.collection('submissions').where('exam_id','==',eid).stream():
        d = doc.to_dict(); d['id'] = doc.id; subs.append(d)
    return jsonify(submissions=sorted(subs, key=lambda x:x.get('submitted_at',''), reverse=True))

@app.route('/api/teacher/exam/<eid>/toggle', methods=['POST'])
def toggle_exam(eid):
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if not FB: return jsonify(success=True)
    ref = db.collection('exams').document(eid)
    d = ref.get().to_dict()
    if d.get('teacher_uid') != user['uid']: return jsonify(error='Forbidden'), 403
    new = not d.get('is_active', True)
    ref.update({'is_active': new})
    return jsonify(success=True, is_active=new)

@app.route('/api/teacher/exam/<eid>', methods=['DELETE'])
def delete_exam(eid):
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if not FB: return jsonify(success=True)
    ref = db.collection('exams').document(eid)
    d = ref.get().to_dict()
    if d.get('teacher_uid') != user['uid']: return jsonify(error='Forbidden'), 403
    ref.delete()
    return jsonify(success=True)

@app.route('/api/student/exams', methods=['GET'])
def student_exams():
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if not FB: return jsonify(exams=[])

    sem = request.args.get('semester','')
    bra = request.args.get('branch','')
    yr  = request.args.get('year','')
    exams = []

    for doc in db.collection('exams').where('is_active','==',True).stream():
        d = doc.to_dict(); d['id'] = doc.id
        ts,tb,ty = d.get('target_semester',''), d.get('target_branch',''), d.get('target_year','')
        if (not ts or ts==sem) and (not tb or tb==bra) and (not ty or ty==yr):
            ex = list(db.collection('submissions')
                      .where('exam_id','==',doc.id)
                      .where('student_uid','==',user['uid']).stream())
            d['already_attempted'] = bool(ex)
            d['my_score'] = ex[0].to_dict().get('score_percent',0) if ex else None
            for q in d.get('questions',[]): q.pop('correct_answer',None); q.pop('explanation',None)
            exams.append(d)

    return jsonify(exams=exams)

@app.route('/api/student/exam/<eid>', methods=['GET'])
def get_exam(eid):
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if not FB: return jsonify(error='DB not connected'), 503
    doc = db.collection('exams').document(eid).get()
    if not doc.exists: return jsonify(error='Not found'), 404
    d = doc.to_dict(); d['id'] = doc.id
    if not d.get('is_active'): return jsonify(error='Exam not active'), 403
    ex = list(db.collection('submissions').where('exam_id','==',eid)
              .where('student_uid','==',user['uid']).stream())
    if ex: return jsonify(error='Already attempted'), 403
    for q in d.get('questions',[]): q.pop('correct_answer',None); q.pop('explanation',None)
    return jsonify(exam=d)

@app.route('/api/student/submit', methods=['POST'])
def submit_exam():
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if not FB: return jsonify(error='DB not connected'), 503

    body = request.get_json()
    eid  = body['exam_id']
    ans  = body.get('answers', {})
    info = body.get('student_info', {})
    tt   = body.get('time_taken', 0)
    pf   = body.get('proctoring_flags', {})

    doc = db.collection('exams').document(eid).get()
    if not doc.exists: return jsonify(error='Exam not found'), 404
    edata = doc.to_dict()

    ex = list(db.collection('submissions').where('exam_id','==',eid)
              .where('student_uid','==',user['uid']).stream())
    if ex: return jsonify(error='Already submitted'), 403

    qs = edata.get('questions', [])
    correct, results = 0, []
    for q in qs:
        qid = str(q['id'])
        sa  = ans.get(qid, '')
        ca  = q.get('correct_answer','')
        ok  = sa == ca
        if ok: correct += 1
        results.append(dict(question_id=qid, question=q['question'],
                            student_answer=sa, correct_answer=ca,
                            is_correct=ok, explanation=q.get('explanation',''),
                            options=q.get('options',{})))

    total = len(qs)
    pct   = round(correct/total*100, 1) if total else 0
    grade = 'F'
    if pct>=90: grade='A+'
    elif pct>=80: grade='A'
    elif pct>=70: grade='B'
    elif pct>=60: grade='C'
    elif pct>=50: grade='D'

    sub = dict(exam_id=eid, exam_title=edata.get('title',''), subject=edata.get('subject',''),
               student_uid=user['uid'], student_email=user.get('email',''),
               student_name=info.get('name',''), roll_number=info.get('roll_number',''),
               semester=info.get('semester',''), branch=info.get('branch',''),
               year=info.get('year',''), answers=ans, results=results,
               correct=correct, total=total, score_percent=pct, grade=grade,
               time_taken=tt, proctoring_flags=pf,
               submitted_at=datetime.now().isoformat())

    ref = db.collection('submissions').add(sub)
    sub['id'] = ref[1].id
    return jsonify(success=True, result=sub)

@app.route('/api/student/results', methods=['GET'])
def student_results():
    user = verify(get_token(request))
    if not user: return jsonify(error='Unauthorized'), 401
    if not FB: return jsonify(results=[])
    res = []
    for doc in db.collection('submissions').where('student_uid','==',user['uid']).stream():
        d = doc.to_dict(); d['id'] = doc.id; res.append(d)
    return jsonify(results=sorted(res, key=lambda x:x.get('submitted_at',''), reverse=True))

@app.route('/api/user/profile', methods=['GET','POST'])
def user_profile():
    try:
        token = get_token(request)
        user = verify(token)
        if not user:
            print(f"Unauthorized: token={token}")
            return jsonify(error='Unauthorized'), 401
        if not FB:
            if request.method == 'POST':
                return jsonify(success=True)
            return jsonify(profile=None, success=True)
        
        ref = db.collection('users').document(user['uid'])
        if request.method == 'POST':
            body = request.get_json() or {}
            body.update(uid=user['uid'], email=user.get('email',''),
                        updated_at=datetime.now().isoformat())
            ref.set(body, merge=True)
            return jsonify(success=True)
        
        doc = ref.get()
        profile = json_safe(doc.to_dict()) if doc.exists else None
        return jsonify(profile=profile, success=True)
    except Exception as e:
        print(f"Error in user_profile: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify(error=f'Server error: {str(e)}'), 500

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify(
        status='ok',
        firebase_enabled=FB,
        gemini_available=bool(model is not None)
    )

if __name__ == '__main__':
    app.run(debug=False, port=5000)
