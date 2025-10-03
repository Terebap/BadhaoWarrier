import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.utils import formatdate
from flask import current_app
from threading import Thread
from datetime import datetime

class EmailService:
    def __init__(self, app=None):
        self.app = app
    
    def init_app(self, app):
        self.app = app
    
    def send_certificate(self, participant_email, participant_name, certificate_buffer, event_title, event_date=None):
        """
        Send certificate via email
        
        Args:
            participant_email (str): Recipient email
            participant_name (str): Recipient name
            certificate_buffer: PDF certificate buffer
            event_title (str): Event title
            event_date (str): Event date
        
        Returns:
            bool: Success status
        """
        try:
            if not self.app:
                logging.error("Email service not initialized with Flask app")
                return False
            
            msg = MIMEMultipart()
            msg['From'] = self.app.config['MAIL_DEFAULT_SENDER']
            msg['To'] = participant_email
            msg['Date'] = formatdate(localtime=True)
            msg['Subject'] = f"Your Certificate for {event_title}"
            
            # Email body
            body = self._create_email_body(participant_name, event_title, event_date)
            msg.attach(MIMEText(body, 'plain'))
            
            # HTML alternative
            html_body = self._create_html_email_body(participant_name, event_title, event_date)
            msg.attach(MIMEText(html_body, 'html'))
            
            # Attach certificate
            certificate_buffer.seek(0)
            part = MIMEApplication(certificate_buffer.read(), _subtype="pdf")
            part.add_header('Content-Disposition', 'attachment', 
                          filename=f"Certificate_{participant_name.replace(' ', '_')}.pdf")
            msg.attach(part)
            
            # Send email
            return self._send_email(msg, participant_email)
            
        except Exception as e:
            logging.error(f"Email sending error for {participant_email}: {str(e)}")
            return False
    
    def send_bulk_certificates(self, certificates_data):
        """
        Send certificates in bulk using threading
        
        Args:
            certificates_data (list): List of certificate data dictionaries
        
        Returns:
            dict: Results with success/failure counts
        """
        results = {
            'total': len(certificates_data),
            'successful': 0,
            'failed': 0,
            'errors': []
        }
        
        threads = []
        
        for data in certificates_data:
            thread = Thread(target=self._send_single_certificate, args=(data, results))
            thread.start()
            threads.append(thread)
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        return results
    
    def _send_single_certificate(self, data, results):
        """Send single certificate (thread target)"""
        try:
            success = self.send_certificate(
                data['email'],
                data['name'],
                data['certificate_buffer'],
                data['event_title'],
                data.get('event_date')
            )
            
            if success:
                results['successful'] += 1
            else:
                results['failed'] += 1
                results['errors'].append(f"Failed to send to {data['email']}")
        except Exception as e:
            results['failed'] += 1
            results['errors'].append(f"Error sending to {data.get('email', 'unknown')}: {str(e)}")
    
    def _create_email_body(self, participant_name, event_title, event_date=None):
        """Create plain text email body"""
        body = f"""
Dear {participant_name},

Congratulations on your achievement!

You have successfully completed {event_title}.
        
Please find your certificate of achievement attached to this email.

This certificate verifies your participation and accomplishment in the event.

You can verify your certificate anytime by scanning the QR code on the document.

Best regards,
The EventEye Team

---
EventEye Certificate Automation
https://eventeye.com
        """
        
        if event_date:
            body = body.replace("completed {event_title}.", f"completed {event_title} on {event_date}.")
        
        return body.strip()
    
    def _create_html_email_body(self, participant_name, event_title, event_date=None):
        """Create HTML email body"""
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; }}
        .content {{ padding: 30px; background: #f8f9fa; }}
        .footer {{ padding: 20px; text-align: center; color: #666; font-size: 12px; }}
        .button {{ display: inline-block; padding: 12px 24px; background: #6366f1; color: white; text-decoration: none; border-radius: 5px; margin: 10px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎉 Congratulations!</h1>
        </div>
        <div class="content">
            <h2>Dear {participant_name},</h2>
            <p>We're excited to inform you that you have successfully completed <strong>{event_title}</strong>.</p>
            
            {"<p>Event Date: " + event_date + "</p>" if event_date else ""}
            
            <p>Your certificate of achievement is attached to this email. This digital certificate includes:</p>
            <ul>
                <li>Your name and achievement details</li>
                <li>QR code for instant verification</li>
                <li>Professional design suitable for sharing</li>
            </ul>
            
            <p>You can download and share your certificate with employers, colleagues, and on professional networks.</p>
            
            <p>Best regards,<br>
            <strong>The EventEye Team</strong></p>
        </div>
        <div class="footer">
            <p>EventEye Certificate Automation System<br>
            <a href="https://eventeye.com">https://eventeye.com</a></p>
        </div>
    </div>
</body>
</html>
        """
        return html
    
    def _send_email(self, msg, recipient_email):
        """Send email using SMTP"""
        try:
            with smtplib.SMTP(self.app.config['MAIL_SERVER'], self.app.config['MAIL_PORT']) as server:
                server.starttls()
                server.login(self.app.config['MAIL_USERNAME'], self.app.config['MAIL_PASSWORD'])
                server.send_message(msg)
            
            logging.info(f"Email sent successfully to {recipient_email}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to send email to {recipient_email}: {str(e)}")
            return False
    
    def send_notification(self, organizer_email, event_title, certificate_count):
        """Send notification to organizer"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.app.config['MAIL_DEFAULT_SENDER']
            msg['To'] = organizer_email
            msg['Subject'] = f"Certificate Generation Complete - {event_title}"
            
            body = f"""
Hello,

Your certificate generation for "{event_title}" has been completed successfully.

Total certificates generated: {certificate_count}

The certificates have been sent to all participants via email.

You can view the delivery status and download reports from your EventEye dashboard.

Best regards,
EventEye Automation System
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            return self._send_email(msg, organizer_email)
            
        except Exception as e:
            logging.error(f"Notification email failed: {str(e)}")
            return False