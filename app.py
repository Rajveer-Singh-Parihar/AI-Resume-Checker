from flask import Flask, render_template, request, jsonify, Response
import os
import re
from datetime import datetime
from collections import Counter

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

class SimpleResumeAnalyzer:
    def __init__(self):
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
            'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did',
            'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that',
            'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'
        }
        
    def extract_text(self, file_path):
        """Extract text from TXT file only"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    return file.read()
            except:
                return ""
        except:
            return ""
    
    def calculate_ats_score(self, resume_text, job_description=""):
        """Calculate ATS compatibility score"""
        score = 85
        issues = []
        
        # Length check
        word_count = len(resume_text.split())
        if word_count < 150:
            score -= 20
            issues.append("Resume too short (add more details)")
        elif word_count > 1000:
            score -= 10
            issues.append("Resume might be too long")
        
        # Contact info check
        if '@' not in resume_text:
            score -= 15
            issues.append("No email address found")
        
        # Check for weak phrases
        weak_phrases = ['responsible for', 'worked on', 'helped with']
        weak_count = sum(1 for phrase in weak_phrases if phrase.lower() in resume_text.lower())
        if weak_count > 2:
            score -= 10
            issues.append("Too many weak phrases - use action verbs")
        
        # Job description matching
        if job_description:
            resume_keywords = set(self.extract_keywords(resume_text))
            job_keywords = set(self.extract_keywords(job_description))
            if job_keywords:
                match_ratio = len(resume_keywords.intersection(job_keywords)) / len(job_keywords)
                if match_ratio < 0.3:
                    score -= 15
                    issues.append("Low keyword match with job description")
        
        return max(0, min(100, score)), issues
    
    def extract_keywords(self, text, top_n=20):
        """Extract keywords using simple word frequency"""
        # Clean text
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = text.split()
        
        # Filter words
        filtered_words = [word for word in words if len(word) > 2 and word not in self.stop_words]
        
        # Count frequency
        word_freq = Counter(filtered_words)
        return [word for word, count in word_freq.most_common(top_n)]
    
    def generate_suggestions(self, resume_text, ats_score, missing_keywords):
        """Generate improvement suggestions"""
        suggestions = []
        
        if ats_score < 70:
            suggestions.append({
                "category": "Overall",
                "suggestion": "Your resume needs improvement. Focus on adding achievements and metrics.",
                "priority": "high"
            })
        
        if missing_keywords:
            suggestions.append({
                "category": "Keywords",
                "suggestion": f"Add these keywords: {', '.join(missing_keywords[:5])}",
                "priority": "high"
            })
        
        # Check for weak phrases
        if 'responsible for' in resume_text.lower():
            suggestions.append({
                "category": "Language",
                "suggestion": "Replace 'responsible for' with action verbs like 'managed', 'led', 'developed'",
                "priority": "medium"
            })
        
        # Check for achievements
        if not any(word in resume_text.lower() for word in ['achieved', 'improved', 'increased', '%']):
            suggestions.append({
                "category": "Impact",
                "suggestion": "Add quantifiable achievements (e.g., 'increased sales by 20%')",
                "priority": "medium"
            })
        
        return suggestions

# Initialize analyzer
analyzer = SimpleResumeAnalyzer()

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
        
        # Save file
        filename = file.filename.replace(' ', '_')
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        # Extract text
        resume_text = analyzer.extract_text(file_path)
        
        if not resume_text.strip():
            os.remove(file_path)
            return jsonify({'error': 'Could not read file content'}), 400
        
        # Analyze resume
        ats_score, issues = analyzer.calculate_ats_score(resume_text, job_description)
        resume_keywords = analyzer.extract_keywords(resume_text)
        job_keywords = analyzer.extract_keywords(job_description) if job_description else []
        missing_keywords = [kw for kw in job_keywords if kw not in resume_keywords]
        suggestions = analyzer.generate_suggestions(resume_text, ats_score, missing_keywords)
        
        # Simple metrics
        word_count = len(resume_text.split())
        sentence_count = len([s for s in resume_text.split('.') if s.strip()])
        
        # Clean up
        os.remove(file_path)
        
        return jsonify({
            'ats_score': round(ats_score, 1),
            'ats_issues': issues,
            'resume_keywords': resume_keywords[:15],
            'job_keywords': job_keywords[:15],
            'missing_keywords': missing_keywords[:10],
            'suggestions': suggestions,
            'readability': {
                'word_count': word_count,
                'sentence_count': sentence_count,
                'keyword_count': len(resume_keywords)
            },
            'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/generate_report', methods=['POST'])
def generate_report():
    """Generate simple text report"""
    try:
        data = request.json
        
        report = f"""RESUME ANALYSIS REPORT
=====================
Date: {data.get('analysis_date', 'N/A')}
ATS Score: {data.get('ats_score', 0)}/100

ISSUES FOUND:
"""
        for issue in data.get('ats_issues', []):
            report += f"• {issue}\n"
        
        report += f"\nSUGGESTIONS:\n"
        for suggestion in data.get('suggestions', []):
            report += f"• {suggestion['category']}: {suggestion['suggestion']}\n"
        
        report += f"\nMISSING KEYWORDS:\n"
        missing = data.get('missing_keywords', [])
        if missing:
            report += ", ".join(missing)
        else:
            report += "None identified"
        
        return Response(
            report,
            mimetype="text/plain",
            headers={"Content-disposition": f"attachment; filename=resume_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"}
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Simple Resume Checker Starting...")
    print("📱 Open: http://localhost:5000")
    print("📝 Supports: TXT files only")
    app.run(debug=True, port=5000)
