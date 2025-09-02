# AI Resume Checker 🤖

A beautiful, interactive AI-powered resume checker that evaluates resumes for ATS compatibility, keyword optimization, and provides improvement suggestions with stunning animations and modern UI.

## Features ✨

- **Smart File Upload**: Drag & drop or click to upload PDF, DOCX, or TXT resumes
- **ATS Compatibility Scoring**: Real-time analysis with animated progress bars
- **Keyword Analysis**: Compare resume keywords with job descriptions
- **Interactive Dashboard**: Beautiful charts and visualizations using Plotly
- **AI-Powered Suggestions**: Get personalized improvement recommendations
- **PDF Report Generation**: Download detailed analysis reports
- **Animated UI**: Smooth animations and eye-catching visual effects

## Installation 🚀

1. Clone or download this project
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Download spaCy English model:
```bash
python -m spacy download en_core_web_sm
```

4. Run the application:
```bash
python app.py
```

5. Open your browser and go to `http://localhost:5000`

## Technology Stack 🛠️

- **Backend**: Flask (Python)
- **AI/ML**: spaCy, NLTK, scikit-learn
- **File Processing**: PyPDF2, python-docx
- **Visualizations**: Plotly, matplotlib, wordcloud
- **PDF Generation**: ReportLab
- **Frontend**: HTML5, CSS3, JavaScript with animations

## How It Works 🔍

1. **Upload Resume**: Drag and drop your resume file
2. **Add Job Description**: Optionally paste a job description for better analysis
3. **AI Analysis**: Our AI analyzes ATS compatibility, keywords, and readability
4. **Get Results**: View your score, suggestions, and keyword analysis
5. **Download Report**: Generate a PDF report with all findings

## Features in Detail 📊

### ATS Scoring
- Checks formatting compatibility
- Analyzes keyword density
- Evaluates readability metrics
- Identifies parsing issues

### Keyword Analysis
- Extracts important keywords using NLP
- Compares with job description keywords
- Identifies missing critical terms
- Visual keyword frequency charts

### Smart Suggestions
- Language improvement recommendations
- Formatting optimization tips
- Content structure advice
- Priority-based feedback

## File Support 📁

- **PDF**: Full text extraction
- **DOCX**: Microsoft Word documents
- **TXT**: Plain text files

## Browser Compatibility 🌐

- Chrome (recommended)
- Firefox
- Safari
- Edge

## Future Enhancements 🚀

- LinkedIn API integration
- Multilingual support
- Grammar checking
- Industry-specific analysis
- Machine learning model training

---

**Built with ❤️ using AI and modern web technologies**
