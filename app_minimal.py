import os
import re
from datetime import datetime
from collections import Counter
try:
    from flask import Flask, render_template, request, jsonify, Response
    from werkzeug.utils import secure_filename
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False
    print("Flask not installed. Please run: pip install flask")

if FLASK_AVAILABLE:
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your-secret-key-here'
    app.config['UPLOAD_FOLDER'] = 'uploads'
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    class BasicResumeAnalyzer:
        def __init__(self):
            self.stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
            
        def extract_text(self, file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    return file.read()
            except:
                return ""
        
        def calculate_ats_score(self, resume_text, job_description=""):
            score = 85
            issues = []
            
            if len(resume_text.strip()) < 100:
                score -= 20
                issues.append("Resume too short")
            
            if len(resume_text.split()) < 200:
                score -= 10
                issues.append("Consider adding more details")
            
            return max(0, min(100, score)), issues
        
        def extract_keywords(self, text, top_n=15):
            text = re.sub(r'[^\w\s]', ' ', text.lower())
            words = [w for w in text.split() if w not in self.stop_words and len(w) > 2]
            return [word for word, count in Counter(words).most_common(top_n)]
        
        def generate_suggestions(self, resume_text, ats_score):
            suggestions = []
            if ats_score < 80:
                suggestions.append({
                    "category": "Content", 
                    "suggestion": "Add more specific achievements and metrics",
                    "priority": "high"
                })
            if 'responsible for' in resume_text.lower():
                suggestions.append({
                    "category": "Language",
                    "suggestion": "Replace 'responsible for' with action verbs like 'managed', 'led', 'developed'",
                    "priority": "medium"
                })
            return suggestions

    analyzer = BasicResumeAnalyzer()

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/analyze', methods=['POST'])
    def analyze_resume():
        try:
            file = request.files.get('resume')
            job_description = request.form.get('job_description', '')
            
            if not file or file.filename == '':
                return jsonify({'error': 'No file uploaded'}), 400
            
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            resume_text = analyzer.extract_text(file_path)
            
            if not resume_text.strip():
                return jsonify({'error': 'Could not extract text from file'}), 400
            
            ats_score, ats_issues = analyzer.calculate_ats_score(resume_text, job_description)
            resume_keywords = analyzer.extract_keywords(resume_text)
            job_keywords = analyzer.extract_keywords(job_description) if job_description else []
            missing_keywords = [kw for kw in job_keywords if kw not in resume_keywords]
            suggestions = analyzer.generate_suggestions(resume_text, ats_score)
            
            word_count = len(resume_text.split())
            readability = {
                'flesch_score': 75,  # Default good score
                'word_count': word_count,
                'sentence_count': len([s for s in resume_text.split('.') if s.strip()]),
                'avg_sentence_length': word_count / max(1, len([s for s in resume_text.split('.') if s.strip()]))
            }
            
            os.remove(file_path)
            
            return jsonify({
                'ats_score': round(ats_score, 1),
                'ats_issues': ats_issues,
                'resume_keywords': resume_keywords,
                'job_keywords': job_keywords,
                'missing_keywords': missing_keywords,
                'suggestions': suggestions,
                'wordcloud_data': {kw: resume_text.lower().count(kw) for kw in resume_keywords},
                'readability': readability,
                'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/generate_report', methods=['POST'])
    def generate_report():
        try:
            data = request.json
            report_content = f"""AI RESUME ANALYSIS REPORT
========================
Analysis Date: {data.get('analysis_date', 'N/A')}
ATS Score: {data.get('ats_score', 0)}/100

SUGGESTIONS:
"""
            for suggestion in data.get('suggestions', []):
                report_content += f"• {suggestion['category']}: {suggestion['suggestion']}\n"
            
            return Response(
                report_content,
                mimetype="text/plain",
                headers={"Content-disposition": f"attachment; filename=resume_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"}
            )
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    if __name__ == '__main__':
        print("🚀 AI Resume Checker Starting...")
        print("📱 Open: http://localhost:5000")
        app.run(debug=True, port=5000)
else:
    print("❌ Flask not installed. Run: pip install flask")
