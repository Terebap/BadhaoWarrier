from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
import uuid

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password = db.Column(db.String(200), nullable=False)
    company = db.Column(db.String(120))
    avatar = db.Column(db.String(200), default='default_avatar.png')
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    events = db.relationship('Event', backref='organizer', lazy=True, cascade='all, delete-orphan')
    templates = db.relationship('CertificateTemplate', backref='creator', lazy=True)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    date = db.Column(db.DateTime, nullable=False)
    location = db.Column(db.String(200))
    organizer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey('certificate_template.id'), default=1)
    status = db.Column(db.String(20), default='draft')  # draft, active, completed, cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    certificates = db.relationship('Certificate', backref='event', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Event {self.title}>'
    
    @property
    def certificate_count(self):
        return len(self.certificates)
    
    @property
    def sent_certificate_count(self):
        return len([c for c in self.certificates if c.status == 'sent'])

class CertificateTemplate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    template_file = db.Column(db.String(200))
    background_image = db.Column(db.String(200))
    font_family = db.Column(db.String(50), default='Helvetica')
    primary_color = db.Column(db.String(7), default='#2C3E50')
    secondary_color = db.Column(db.String(7), default='#2980B9')
    is_default = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    creator_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<CertificateTemplate {self.name}>'

class Certificate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    participant_name = db.Column(db.String(200), nullable=False, index=True)
    participant_email = db.Column(db.String(120), nullable=False, index=True)
    certificate_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey('certificate_template.id'), default=1)
    
    # Status tracking
    status = db.Column(db.String(20), default='pending')  # pending, generated, sent, failed, downloaded
    generated_at = db.Column(db.DateTime)
    sent_at = db.Column(db.DateTime)
    download_count = db.Column(db.Integer, default=0)
    last_downloaded = db.Column(db.DateTime)
    
    # Verification
    qr_code_data = db.Column(db.Text)
    verification_hash = db.Column(db.String(64), unique=True, index=True)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    template = db.relationship('CertificateTemplate', backref='certificates')
    
    def __repr__(self):
        return f'<Certificate {self.certificate_id} for {self.participant_name}>'
    
    def generate_certificate_id(self):
        """Generate a unique certificate ID"""
        if not self.certificate_id:
            self.certificate_id = f"EV{datetime.utcnow().strftime('%y%m%d')}{uuid.uuid4().hex[:6].upper()}"
        return self.certificate_id
    
    def generate_verification_hash(self):
        """Generate verification hash for QR code"""
        import hashlib
        data = f"{self.certificate_id}{self.participant_email}{self.event_id}"
        self.verification_hash = hashlib.sha256(data.encode()).hexdigest()
        return self.verification_hash

class ActivityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_type = db.Column(db.String(50), nullable=False)  # event_created, certificate_generated, etc.
    description = db.Column(db.Text, nullable=False)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', backref='activities')
    
    def __repr__(self):
        return f'<ActivityLog {self.event_type} by {self.user_id}>'

class EmailLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    certificate_id = db.Column(db.Integer, db.ForeignKey('certificate.id'), nullable=False)
    recipient_email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default='sent')  # sent, failed, bounced
    error_message = db.Column(db.Text)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    certificate = db.relationship('Certificate', backref='email_logs')
    
    def __repr__(self):
        return f'<EmailLog {self.subject} to {self.recipient_email}>'