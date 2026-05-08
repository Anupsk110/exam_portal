# ProctorED - Exam Portal 📝

An AI-powered exam management system that automatically generates MCQ papers from documents using Google Gemini AI.

## Features ✨

- 🤖 **AI-Powered MCQ Generation** - Automatically generate multiple choice questions from PDF, DOCX, or TXT files
- 👨‍🏫 **Teacher Dashboard** - Create exams, manage submissions, view analytics
- 👨‍🎓 **Student Portal** - Attempt exams, view results, track performance
- 🔐 **Firebase Authentication** - Secure user authentication
- 📊 **Real-time Analytics** - Track exam statistics and student performance
- 🎯 **Flexible Difficulty Levels** - Choose from Easy, Medium, Hard difficulty
- ⏱️ **Time-Limited Exams** - Configurable exam duration

## Tech Stack 🛠️

- **Backend:** Flask (Python)
- **Frontend:** HTML, CSS, JavaScript
- **Database:** Firebase Firestore
- **AI:** Google Gemini API
- **Authentication:** Firebase Authentication
- **Hosting:** PythonAnywhere / Render

## Prerequisites 📋

- Python 3.10+
- Google Gemini API Key
- Firebase Project with credentials
- Git (for deployment)

## Installation 🚀

### 1. Clone Repository
```bash
git clone https://github.com/YOUR_USERNAME/exam_portal.git
cd exam_portal
```

### 2. Create Virtual Environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Setup Environment Variables
```bash
# Copy .env.example to .env
cp .env.example .env

# Edit .env and add:
GEMINI_API_KEY=your_actual_key
FIREBASE_CRED=firebase-credentials.json
```

### 5. Place Firebase Credentials
- Download your `firebase-credentials.json` from Firebase Console
- Place it in the project root

### 6. Run Application
```bash
python app.py
```

Visit `http://localhost:5000`

## Usage 💻

### For Teachers:
1. Sign up with teacher role
2. Upload a document (PDF, DOCX, TXT)
3. Set exam parameters (questions, difficulty, time limit)
4. Click "Generate AI Exam Paper"
5. Review and publish exam
6. View student submissions and analytics

### For Students:
1. Sign up with student role
2. Browse available exams
3. Attempt exam within time limit
4. Submit answers
5. View instant results and detailed explanations

## Project Structure 📁

```
exam_portal/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── firebase-credentials.json  # Firebase config (DO NOT COMMIT)
├── static/               # Static files (CSS, JS, images)
├── templates/            # HTML templates
│   └── index.html        # Main UI
├── .env                  # Environment variables (DO NOT COMMIT)
├── .env.example          # Environment template
├── .gitignore            # Git ignore rules
└── README.md             # This file
```

## Deployment 🌐

### Deploy on PythonAnywhere (Recommended)

1. **Push to GitHub**
```bash
git add .
git commit -m "Initial commit"
git push origin main
```

2. **Create PythonAnywhere Account**
   - Go to [pythonanywhere.com](https://pythonanywhere.com)
   - Sign up (free tier available)

3. **Clone on PythonAnywhere**
   - Open bash console
   - `git clone https://github.com/YOUR_USERNAME/exam_portal.git`

4. **Configure Web App**
   - Add Python 3.10 + Flask web app
   - Point WSGI file to your project

5. **Add Environment Variables**
   - Set `GEMINI_API_KEY` and `FIREBASE_CRED` in web app settings

6. **Reload & Deploy**
   - Click reload button
   - Access at `https://yourname.pythonanywhere.com`

### Alternative: Deploy on Render

1. Push to GitHub (same as above)
2. Go to [render.com](https://render.com)
3. Create new Web Service from GitHub
4. Configure Python 3.10, add environment variables
5. Deploy!

## Environment Variables 🔑

Create `.env` file in root with:

```
GEMINI_API_KEY=<your_gemini_api_key>
FIREBASE_CRED=firebase-credentials.json
```

Get keys from:
- **Gemini:** https://aistudio.google.com/app/apikeys
- **Firebase:** Firebase Console → Project Settings

## API Endpoints 🔌

### Teacher Routes
- `POST /api/teacher/create-exam` - Create new exam
- `GET /api/teacher/exams` - Get all teacher's exams
- `GET /api/teacher/exam/<eid>/submissions` - View submissions
- `POST /api/teacher/exam/<eid>/toggle` - Activate/deactivate exam
- `DELETE /api/teacher/exam/<eid>` - Delete exam

### Student Routes
- `GET /api/student/exams` - Get available exams
- `GET /api/student/exam/<eid>` - Get exam details
- `POST /api/student/submit` - Submit exam answers
- `GET /api/student/results` - Get student results

### User Routes
- `GET/POST /api/user/profile` - Get/update user profile

## Troubleshooting 🐛

### Gemini API Not Working
- Check `GEMINI_API_KEY` is set correctly
- Verify API is enabled in Google Cloud Console
- Check if API calls are within quota

### Firebase Connection Issues
- Ensure Firestore API is enabled in Google Cloud
- Verify `firebase-credentials.json` path is correct
- Check network connectivity

### Import Errors
- Run: `pip install -r requirements.txt`
- Restart virtual environment

## Contributing 🤝

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License 📜

This project is open source and available under MIT License.

## Contact 📧

For issues and questions, create an issue on GitHub.

---

**Made with ❤️ for college projects**
