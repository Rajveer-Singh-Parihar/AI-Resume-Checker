from flask import Flask, render_template, request, jsonify, Response
import os
import re
from datetime import datetime
from collections import Counter

app = Flask(__name__)
app.config['SECRET_KEY'] = 'resume-checker-secret'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max

# Create upload directory
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

class SimpleResumeChecker:
    def __init__(self):
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
            'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did',
            'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that',
            'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'
        }
        
        self.power_words = [
            'achieved', 'improved', 'developed', 'managed', 'led', 'created', 'implemented',
            'optimized', 'increased', 'reduced', 'designed', 'built', 'launched', 'delivered'
        ]
        
        self.weak_phrases = [
            'responsible for', 'worked on', 'helped with', 'assisted with', 'participated in'
        ]
    
    def read_file(self, file_path):
        """Read text from uploaded file"""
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
    
    def calculate_score(self, resume_text, job_description=""):
        """Calculate resume score"""
        score = 100
        issues = []
        
        # Length check
        word_count = len(resume_text.split())
        if word_count < 150:
            score -= 20
            issues.append("Resume too short (less than 150 words)")
        elif word_count > 1000:
            score -= 10
            issues.append("Resume might be too long")
        
        # Contact info check
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        
        if not re.search(email_pattern, resume_text):
            score -= 15
            issues.append("No email address found")
        
        if not re.search(phone_pattern, resume_text):
            score -= 10
            issues.append("No phone number found")
        
        # Check for weak phrases
        weak_count = 0
        for phrase in self.weak_phrases:
            if phrase.lower() in resume_text.lower():
                weak_count += 1
        
        if weak_count > 2:
            score -= 15
            issues.append(f"Found {weak_count} weak phrases - use action verbs instead")
        
        # Check for power words
        power_count = 0
        for word in self.power_words:
            if word.lower() in resume_text.lower():
                power_count += 1
        
        if power_count < 3:
            score -= 10
            issues.append("Add more action verbs and power words")
        
        # Job description matching
        if job_description:
            resume_keywords = set(self.extract_keywords(resume_text))
            job_keywords = set(self.extract_keywords(job_description))
            
            if job_keywords:
                match_ratio = len(resume_keywords.intersection(job_keywords)) / len(job_keywords)
                if match_ratio < 0.3:
                    score -= 20
                    issues.append("Low keyword match with job description")
                elif match_ratio > 0.7:
                    score += 10
        
        return max(0, min(100, round(score))), issues
    
    def extract_keywords(self, text, top_n=20):
        """Extract important keywords"""
        # Clean text
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = text.split()
        
        # Filter words
        filtered_words = []
        for word in words:
            if (len(word) > 2 and 
                word not in self.stop_words and 
                not word.isdigit()):
                filtered_words.append(word)
        
        # Count frequency
        word_freq = Counter(filtered_words)
        return [word for word, count in word_freq.most_common(top_n)]
    
    def get_suggestions(self, resume_text, score, missing_keywords):
        """Generate improvement suggestions"""
        suggestions = []
        
        if score < 70:
            suggestions.append({
                "category": "Overall",
                "suggestion": "Your resume needs significant improvement. Focus on adding more details and achievements.",
                "priority": "high"
            })
        
        if missing_keywords:
            suggestions.append({
                "category": "Keywords",
                "suggestion": f"Add these relevant keywords: {', '.join(missing_keywords[:5])}",
                "priority": "high"
            })
        
        # Check for common issues
        if 'responsible for' in resume_text.lower():
            suggestions.append({
                "category": "Language",
                "suggestion": "Replace 'responsible for' with action verbs like 'managed', 'led', 'developed'",
                "priority": "medium"
            })
        
        if not any(word in resume_text.lower() for word in ['achieved', 'improved', 'increased']):
            suggestions.append({
                "category": "Impact",
                "suggestion": "Add quantifiable achievements (e.g., 'increased sales by 20%')",
                "priority": "medium"
            })
        
        word_count = len(resume_text.split())
        if word_count < 200:
            suggestions.append({
                "category": "Content",
                "suggestion": "Expand your experience section with more specific details",
                "priority": "medium"
            })
        
        return suggestions

# Initialize checker
checker = SimpleResumeChecker()

@app.route('/')
def index():
    return render_template('simple_index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        file = request.files.get('resume')
        job_description = request.form.get('job_description', '')
        
        if not file or file.filename == '':
            return jsonify({'error': 'Please upload a resume file'}), 400
        
        # Save file
        filename = file.filename.replace(' ', '_')
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        # Read and analyze
        resume_text = checker.read_file(file_path)
        
        if not resume_text.strip():
            os.remove(file_path)
            return jsonify({'error': 'Could not read file content'}), 400
        
        # Perform analysis
        score, issues = checker.calculate_score(resume_text, job_description)
        resume_keywords = checker.extract_keywords(resume_text)
        job_keywords = checker.extract_keywords(job_description) if job_description else []
        missing_keywords = [kw for kw in job_keywords[:10] if kw not in resume_keywords]
        suggestions = checker.get_suggestions(resume_text, score, missing_keywords)
        
        # Calculate metrics
        word_count = len(resume_text.split())
        sentence_count = len([s for s in resume_text.split('.') if s.strip()])
        
        # Clean up
        os.remove(file_path)
        
        return jsonify({
            'success': True,
            'score': score,
            'issues': issues,
            'resume_keywords': resume_keywords[:15],
            'job_keywords': job_keywords[:15],
            'missing_keywords': missing_keywords[:10],
            'suggestions': suggestions,
            'metrics': {
                'word_count': word_count,
                'sentence_count': sentence_count,
                'keyword_count': len(resume_keywords)
            },
            'analysis_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
        
    except Exception as e:
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

@app.route('/download_report', methods=['POST'])
def download_report():
    try:
        data = request.json
        
        report = f"""RESUME ANALYSIS REPORT
=====================
Date: {data.get('analysis_date', 'N/A')}
Score: {data.get('score', 0)}/100

ISSUES FOUND:
"""
        for issue in data.get('issues', []):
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
            headers={"Content-disposition": f"attachment; filename=resume_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"}
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Simple Resume Checker Starting...")
    print("📱 Open: http://localhost:5000")
    print("📝 Supports: TXT files only")
    app.run(debug=True, port=5000)
