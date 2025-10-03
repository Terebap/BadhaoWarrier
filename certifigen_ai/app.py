from flask import Flask, render_template, request, jsonify, send_file, session, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_mail import Mail, Message
from datetime import datetime, timedelta
import pandas as pd
import os
import json
from io import BytesIO
import uuid
from werkzeug.utils import secure_filename
import qrcode
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import logging

# Initialize Flask app
app = Flask(__name__)
app.config.from_pyfile('config.py')

# Initialize extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
mail = Mail(app)

# Login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    company = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    events = db.relationship('Event', backref='organizer', lazy=True)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    date = db.Column(db.DateTime, nullable=False)
    location = db.Column(db.String(200))
    organizer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    template_id = db.Column(db.Integer, default=1)
    certificates = db.relationship('Certificate', backref='event', lazy=True)

class Certificate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    participant_name = db.Column(db.String(200), nullable=False)
    participant_email = db.Column(db.String(120), nullable=False)
    certificate_id = db.Column(db.String(50), unique=True, nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')  # pending, generated, sent, failed
    qr_code = db.Column(db.Text)
    download_count = db.Column(db.Integer, default=0)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Utility Functions
class CertificateGenerator:
    @staticmethod
    def generate_certificate(participant_data, event_data):
        try:
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, 
                                  topMargin=0.5*inch, 
                                  bottomMargin=0.5*inch)
            
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor='#2C3E50',
                alignment=1,
                spaceAfter=30
            )
            
            name_style = ParagraphStyle(
                'CustomName',
                parent=styles['Heading2'],
                fontSize=28,
                textColor='#2980B9',
                alignment=1,
                spaceAfter=20
            )
            
            content_style = ParagraphStyle(
                'CustomContent',
                parent=styles['BodyText'],
                fontSize=14,
                textColor='#34495E',
                alignment=1,
                spaceAfter=12
            )
            
            story = []
            
            # Title
            story.append(Paragraph("CERTIFICATE OF ACHIEVEMENT", title_style))
            story.append(Spacer(1, 20))
            
            # Recognition text
            story.append(Paragraph("This is to certify that", content_style))
            story.append(Spacer(1, 10))
            
            # Participant name
            story.append(Paragraph(participant_data['name'], name_style))
            story.append(Spacer(1, 15))
            
            # Achievement text
            story.append(Paragraph("has successfully completed", content_style))
            story.append(Spacer(1, 10))
            
            # Event title
            story.append(Paragraph(f"<b>{event_data['title']}</b>", content_style))
            story.append(Spacer(1, 10))
            
            # Event details
            event_date = event_data['date'].strftime("%B %d, %Y")
            story.append(Paragraph(f"held on {event_date}", content_style))
            story.append(Spacer(1, 30))
            
            # QR Code
            verification_url = f"https://eventeye.com/verify/{participant_data['certificate_id']}"
            qr = qrcode.QRCode(version=1, box_size=6, border=2)
            qr.add_data(verification_url)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="#2C3E50", back_color="white")
            
            qr_buffer = BytesIO()
            qr_img.save(qr_buffer, format='PNG')
            qr_buffer.seek(0)
            
            qr_image = Image(qr_buffer, width=1.5*inch, height=1.5*inch)
            qr_image.hAlign = 'CENTER'
            story.append(qr_image)
            story.append(Spacer(1, 10))
            
            # Verification text
            story.append(Paragraph("Scan QR code to verify authenticity", 
                                 ParagraphStyle('Small', parent=styles['BodyText'], 
                                              fontSize=10, alignment=1, 
                                              textColor='#7F8C8D')))
            
            doc.build(story)
            buffer.seek(0)
            return buffer
            
        except Exception as e:
            logging.error(f"Certificate generation error: {str(e)}")
            raise e

class AIVerification:
    @staticmethod
    def verify_name(name):
        """AI-powered name verification"""
        import re
        
        # Clean and format name
        cleaned_name = ' '.join([part.capitalize() for part in name.split()])
        
        # Check for suspicious patterns
        suspicious_patterns = [
            r'.*\d+.*',  # Contains numbers
            r'^[a-z]{1,2}$',  # Too short
            r'.*test.*',  # Contains "test"
            r'.*xxx.*',  # Suspicious patterns
            r'^[aeiou]{3,}$',  # Only vowels
            r'.*admin.*',  # Admin related
            r'.*fake.*',  # Fake indicators
        ]
        
        issues = []
        for pattern in suspicious_patterns:
            if re.match(pattern, name.lower()):
                issues.append("Name contains suspicious patterns")
                break
        
        # Check length
        if len(name.strip()) < 2:
            issues.append("Name is too short")
        
        # Check for special characters (allow only letters, spaces, and basic punctuation)
        if re.search(r'[^a-zA-Z\s\-\.\']', name):
            issues.append("Name contains invalid characters")
        
        return {
            'original_name': name,
            'suggested_name': cleaned_name,
            'is_valid': len(issues) == 0,
            'issues': issues,
            'confidence': 'high' if len(issues) == 0 else 'low'
        }

class EmailService:
    @staticmethod
    def send_certificate(participant_email, participant_name, certificate_buffer, event_title):
        try:
            msg = MIMEMultipart()
            msg['From'] = app.config['MAIL_DEFAULT_SENDER']
            msg['To'] = participant_email
            msg['Subject'] = f"Your Certificate for {event_title}"
            
            body = f"""
            Dear {participant_name},
            
            Congratulations on completing {event_title}!
            
            Please find your certificate of achievement attached to this email.
            
            You can also verify your certificate anytime by scanning the QR code.
            
            Best regards,
            The EventEye Team
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach certificate
            part = MIMEApplication(certificate_buffer.read(), _subtype="pdf")
            part.add_header('Content-Disposition', 'attachment', 
                          filename=f"Certificate_{participant_name}.pdf")
            msg.attach(part)
            
            # Send email
            with smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT']) as server:
                server.starttls()
                server.login(app.config['MAIL_USERNAME'], app.config['MAIL_PASSWORD'])
                server.send_message(msg)
            
            return True
        except Exception as e:
            logging.error(f"Email sending error: {str(e)}")
            return False

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        company = request.form.get('company')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return render_template('register.html')
        
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(username=username, email=email, password=hashed_password, company=company)
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Login failed. Check email and password.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get user events with certificate counts
    events = Event.query.filter_by(organizer_id=current_user.id).all()
    
    event_stats = []
    for event in events:
        total_certs = Certificate.query.filter_by(event_id=event.id).count()
        sent_certs = Certificate.query.filter_by(event_id=event.id, status='sent').count()
        event_stats.append({
            'event': event,
            'total_certificates': total_certs,
            'sent_certificates': sent_certs
        })
    
    # Overall stats
    total_events = len(events)
    total_certificates = sum(stat['total_certificates'] for stat in event_stats)
    total_sent = sum(stat['sent_certificates'] for stat in event_stats)
    
    return render_template('dashboard.html', 
                         event_stats=event_stats,
                         total_events=total_events,
                         total_certificates=total_certificates,
                         total_sent=total_sent)

@app.route('/create_event', methods=['GET', 'POST'])
@login_required
def create_event():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        date = datetime.strptime(request.form.get('date'), '%Y-%m-%d')
        location = request.form.get('location')
        
        event = Event(
            title=title,
            description=description,
            date=date,
            location=location,
            organizer_id=current_user.id
        )
        db.session.add(event)
        db.session.commit()
        
        flash('Event created successfully!', 'success')
        return redirect(url_for('event_certificates', event_id=event.id))
    
    return render_template('create_event.html')

@app.route('/event/<int:event_id>/certificates')
@login_required
def event_certificates(event_id):
    event = Event.query.get_or_404(event_id)
    if event.organizer_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    certificates = Certificate.query.filter_by(event_id=event_id).all()
    return render_template('certificates.html', event=event, certificates=certificates)

@app.route('/api/upload_participants', methods=['POST'])
@login_required
def upload_participants():
    try:
        event_id = request.form.get('event_id')
        file = request.files.get('file')
        
        if not file:
            return jsonify({'error': 'No file uploaded'}), 400
        
        # Read CSV
        df = pd.read_csv(file)
        
        if 'Name' not in df.columns or 'Email' not in df.columns:
            return jsonify({'error': 'CSV must contain Name and Email columns'}), 400
        
        results = []
        for index, row in df.iterrows():
            # AI verification
            verification = AIVerification.verify_name(row['Name'])
            
            certificate_id = str(uuid.uuid4())[:8].upper()
            
            certificate = Certificate(
                participant_name=verification['suggested_name'],
                participant_email=row['Email'],
                certificate_id=certificate_id,
                event_id=event_id,
                status='pending'
            )
            
            db.session.add(certificate)
            results.append({
                'original_name': row['Name'],
                'verified_name': verification['suggested_name'],
                'email': row['Email'],
                'is_valid': verification['is_valid'],
                'issues': verification['issues']
            })
        
        db.session.commit()
        return jsonify({'success': True, 'results': results, 'total': len(results)})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate_certificates', methods=['POST'])
@login_required
def generate_certificates():
    try:
        event_id = request.json.get('event_id')
        event = Event.query.get_or_404(event_id)
        
        if event.organizer_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        
        pending_certificates = Certificate.query.filter_by(
            event_id=event_id, 
            status='pending'
        ).all()
        
        results = []
        for certificate in pending_certificates:
            try:
                participant_data = {
                    'name': certificate.participant_name,
                    'email': certificate.participant_email,
                    'certificate_id': certificate.certificate_id
                }
                
                event_data = {
                    'title': event.title,
                    'date': event.date
                }
                
                # Generate certificate
                pdf_buffer = CertificateGenerator.generate_certificate(participant_data, event_data)
                
                # Send email
                email_sent = EmailService.send_certificate(
                    certificate.participant_email,
                    certificate.participant_name,
                    pdf_buffer,
                    event.title
                )
                
                if email_sent:
                    certificate.status = 'sent'
                    results.append({
                        'name': certificate.participant_name,
                        'status': 'sent',
                        'email': certificate.participant_email
                    })
                else:
                    certificate.status = 'failed'
                    results.append({
                        'name': certificate.participant_name,
                        'status': 'failed',
                        'error': 'Email sending failed'
                    })
                
            except Exception as e:
                certificate.status = 'failed'
                results.append({
                    'name': certificate.participant_name,
                    'status': 'failed',
                    'error': str(e)
                })
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'results': results,
            'total_processed': len(pending_certificates),
            'successful': len([r for r in results if r['status'] == 'sent'])
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download_certificate/<certificate_id>')
def download_certificate(certificate_id):
    certificate = Certificate.query.filter_by(certificate_id=certificate_id).first_or_404()
    event = Event.query.get(certificate.event_id)
    
    participant_data = {
        'name': certificate.participant_name,
        'email': certificate.participant_email,
        'certificate_id': certificate.certificate_id
    }
    
    event_data = {
        'title': event.title,
        'date': event.date
    }
    
    pdf_buffer = CertificateGenerator.generate_certificate(participant_data, event_data)
    
    certificate.download_count += 1
    db.session.commit()
    
    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name=f"Certificate_{certificate.participant_name}.pdf",
        mimetype='application/pdf'
    )

@app.route('/verify/<certificate_id>')
def verify_certificate(certificate_id):
    certificate = Certificate.query.filter_by(certificate_id=certificate_id).first()
    
    if not certificate:
        return jsonify({'status': 'not_found', 'message': 'Certificate not found'}), 404
    
    event = Event.query.get(certificate.event_id)
    
    return jsonify({
        'status': 'verified',
        'participant_name': certificate.participant_name,
        'event_title': event.title,
        'event_date': event.date.strftime("%B %d, %Y"),
        'organizer': event.organizer.username,
        'issued_at': certificate.generated_at.strftime("%B %d, %Y")
    })

# API routes for dashboard
@app.route('/api/dashboard/stats')
@login_required
def dashboard_stats():
    events = Event.query.filter_by(organizer_id=current_user.id).all()
    
    total_events = len(events)
    total_certificates = sum(
        Certificate.query.filter_by(event_id=event.id).count() 
        for event in events
    )
    sent_certificates = sum(
        Certificate.query.filter_by(event_id=event.id, status='sent').count() 
        for event in events
    )
    
    # Recent activity
    recent_certificates = Certificate.query.join(Event).filter(
        Event.organizer_id == current_user.id
    ).order_by(Certificate.generated_at.desc()).limit(10).all()
    
    recent_activity = [{
        'participant_name': cert.participant_name,
        'event_title': cert.event.title,
        'status': cert.status,
        'time': cert.generated_at.strftime("%Y-%m-%d %H:%M")
    } for cert in recent_certificates]
    
    return jsonify({
        'total_events': total_events,
        'total_certificates': total_certificates,
        'sent_certificates': sent_certificates,
        'recent_activity': recent_activity
    })

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)