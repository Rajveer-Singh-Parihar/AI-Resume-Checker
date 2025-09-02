from flask import Flask, render_template, request, jsonify
import os
import re
from werkzeug.utils import secure_filename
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
        self.stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'}
        
    def extract_text_from_txt(self, file_path):
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except Exception as e:
            print(f"Error extracting TXT: {e}")
            return ""
    
    def extract_text(self, file_path):
        """Extract text based on file extension - simplified version"""
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.txt':
            return self.extract_text_from_txt(file_path)
        else:
            return "Please use TXT files for now. PDF and DOCX support will be added after installing dependencies."
    
    def calculate_ats_score(self, resume_text, job_description=""):
        """Calculate ATS compatibility score"""
        score = 100
        issues = []
        
        # Check for formatting issues
        if len(resume_text.strip()) < 100:
            score -= 20
            issues.append("Resume too short")
        
        # Check for special characters that might cause parsing issues
        special_chars = ['•', '★', '◆', '▪', '►']
        for char in special_chars:
            if char in resume_text:
                score -= 5
                issues.append(f"Special character '{char}' may cause ATS parsing issues")
        
        # Check for tables (simplified detection)
        if '\t' in resume_text or '|' in resume_text:
            score -= 10
            issues.append("Tables detected - may cause ATS parsing issues")
        
        # Simple readability check
        sentences = resume_text.split('.')
        avg_sentence_length = sum(len(s.split()) for s in sentences) / max(1, len(sentences))
        if avg_sentence_length > 25:
            score -= 10
            issues.append("Sentences too long - may affect readability")
        
        # Keyword matching with job description
        if job_description:
            similarity = self.calculate_simple_similarity(resume_text, job_description)
            keyword_score = similarity * 30
            score = max(0, min(100, score + keyword_score - 15))
        
        return max(0, min(100, score)), issues
    
    def calculate_simple_similarity(self, resume_text, job_description):
        """Simple similarity calculation without sklearn"""
        resume_words = set(self.extract_simple_keywords(resume_text))
        job_words = set(self.extract_simple_keywords(job_description))
        
        if not job_words:
            return 0.5
        
        intersection = resume_words.intersection(job_words)
        union = resume_words.union(job_words)
        
        return len(intersection) / len(union) if union else 0
    
    def extract_simple_keywords(self, text, top_n=20):
        """Extract keywords using simple word frequency"""
        # Clean and tokenize text
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = text.split()
        
        # Filter out stop words and short words
        words = [word for word in words if word not in self.stop_words and len(word) > 2]
        
        # Count frequency
        word_freq = Counter(words)
        return [word for word, freq in word_freq.most_common(top_n)]
    
    def generate_suggestions(self, resume_text, ats_score, missing_keywords):
        """Generate improvement suggestions"""
        suggestions = []
        
        if ats_score < 70:
            suggestions.append({
                "category": "ATS Compatibility",
                "suggestion": "Improve ATS compatibility by using standard fonts and avoiding complex formatting",
                "priority": "high"
            })
        
        if missing_keywords:
            suggestions.append({
                "category": "Keywords",
                "suggestion": f"Consider adding these relevant keywords: {', '.join(missing_keywords[:5])}",
                "priority": "high"
            })
        
        # Check for power verbs
        weak_verbs = ['responsible for', 'worked on', 'helped with', 'assisted']
        power_verbs = ['achieved', 'implemented', 'optimized', 'developed', 'led', 'managed']
        
        for weak_verb in weak_verbs:
            if weak_verb.lower() in resume_text.lower():
                suggestions.append({
                    "category": "Language",
                    "suggestion": f"Replace '{weak_verb}' with stronger action verbs like: {', '.join(power_verbs[:3])}",
                    "priority": "medium"
                })
        
        # Check resume length
        word_count = len(resume_text.split())
        if word_count < 200:
            suggestions.append({
                "category": "Content",
                "suggestion": "Resume appears too short. Consider adding more details about your experience and achievements",
                "priority": "medium"
            })
        elif word_count > 800:
            suggestions.append({
                "category": "Content",
                "suggestion": "Resume might be too long. Consider condensing to 1-2 pages for better readability",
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
        # Get uploaded file and job description
        file = request.files.get('resume')
        job_description = request.form.get('job_description', '')
        
        if not file or file.filename == '':
            return jsonify({'error': 'No file uploaded'}), 400
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        # Extract text from resume
        resume_text = analyzer.extract_text(file_path)
        
        if not resume_text.strip():
            return jsonify({'error': 'Could not extract text from file'}), 400
        
        # Analyze resume
        ats_score, ats_issues = analyzer.calculate_ats_score(resume_text, job_description)
        resume_keywords = analyzer.extract_simple_keywords(resume_text)
        job_keywords = analyzer.extract_simple_keywords(job_description) if job_description else []
        
        # Find missing keywords
        missing_keywords = [kw for kw in job_keywords if kw not in resume_keywords]
        
        # Generate suggestions
        suggestions = analyzer.generate_suggestions(resume_text, ats_score, missing_keywords)
        
        # Simple readability metrics
        word_count = len(resume_text.split())
        sentence_count = len([s for s in resume_text.split('.') if s.strip()])
        avg_sentence_length = word_count / max(1, sentence_count)
        
        readability = {
            'flesch_score': max(0, min(100, 100 - (avg_sentence_length * 2))),  # Simple approximation
            'word_count': word_count,
            'sentence_count': sentence_count,
            'avg_sentence_length': round(avg_sentence_length, 1)
        }
        
        # Clean up uploaded file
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
    """Generate simple text report"""
    try:
        data = request.json
        
        # Create simple text report
        report_content = f"""
AI RESUME ANALYSIS REPORT
========================

Analysis Date: {data.get('analysis_date', 'N/A')}

ATS COMPATIBILITY SCORE: {data.get('ats_score', 0)}/100

READABILITY METRICS:
- Word Count: {data.get('readability', {}).get('word_count', 0)}
- Sentence Count: {data.get('readability', {}).get('sentence_count', 0)}
- Average Sentence Length: {data.get('readability', {}).get('avg_sentence_length', 0)}

IMPROVEMENT SUGGESTIONS:
"""
        
        for suggestion in data.get('suggestions', []):
            report_content += f"• {suggestion['category']}: {suggestion['suggestion']}\n"
        
        report_content += f"\nMISSING KEYWORDS:\n"
        missing_keywords = data.get('missing_keywords', [])
        if missing_keywords:
            report_content += ", ".join(missing_keywords[:10])
        else:
            report_content += "No missing keywords identified."
        
        # Return as downloadable text file
        from flask import Response
        return Response(
            report_content,
            mimetype="text/plain",
            headers={"Content-disposition": f"attachment; filename=resume_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"}
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Starting AI Resume Checker...")
    print("📝 Note: Currently supports TXT files. Install dependencies for PDF/DOCX support.")
    app.run(debug=True, port=5000)
