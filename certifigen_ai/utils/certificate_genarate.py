import os
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, letter, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.lib.units import inch, cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import qrcode
from PIL import Image as PILImage
import logging

class CertificateGenerator:
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.setup_styles()
        self.setup_fonts()
    
    def setup_fonts(self):
        """Register custom fonts"""
        try:
            # You can add custom font files in static/fonts/
            fonts_dir = os.path.join(os.path.dirname(__file__), '..', 'static', 'fonts')
            
            # Example: Register a custom font
            # if os.path.exists(os.path.join(fonts_dir, 'GreatVibes-Regular.ttf')):
            #     pdfmetrics.registerFont(TTFont('GreatVibes', 'GreatVibes-Regular.ttf'))
            
            pass
        except Exception as e:
            logging.warning(f"Could not setup custom fonts: {e}")
    
    def setup_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.title_style = ParagraphStyle(
            'CertificateTitle',
            parent=self.styles['Heading1'],
            fontSize=36,
            textColor=HexColor('#2C3E50'),
            alignment=TA_CENTER,
            spaceAfter=30,
            fontName='Helvetica-Bold'
        )
        
        # Name style
        self.name_style = ParagraphStyle(
            'ParticipantName',
            parent=self.styles['Heading2'],
            fontSize=32,
            textColor=HexColor('#2980B9'),
            alignment=TA_CENTER,
            spaceAfter=25,
            fontName='Helvetica-Bold'
        )
        
        # Content style
        self.content_style = ParagraphStyle(
            'CertificateContent',
            parent=self.styles['BodyText'],
            fontSize=16,
            textColor=HexColor('#34495E'),
            alignment=TA_CENTER,
            spaceAfter=12,
            fontName='Helvetica'
        )
        
        # Detail style
        self.detail_style = ParagraphStyle(
            'CertificateDetail',
            parent=self.styles['BodyText'],
            fontSize=12,
            textColor=HexColor('#7F8C8D'),
            alignment=TA_CENTER,
            spaceAfter=6,
            fontName='Helvetica-Oblique'
        )
        
        # Small style for verification
        self.small_style = ParagraphStyle(
            'SmallText',
            parent=self.styles['BodyText'],
            fontSize=10,
            textColor=HexColor('#95a5a6'),
            alignment=TA_CENTER,
            spaceAfter=0,
            fontName='Helvetica'
        )
    
    def generate_certificate(self, participant_data, event_data, template='professional'):
        """
        Generate a certificate PDF
        
        Args:
            participant_data (dict): Participant information
            event_data (dict): Event information
            template (str): Template type ('professional', 'elegant', 'modern')
        
        Returns:
            BytesIO: PDF file buffer
        """
        try:
            buffer = BytesIO()
            
            if template == 'elegant':
                doc = self._create_elegant_certificate(buffer, participant_data, event_data)
            elif template == 'modern':
                doc = self._create_modern_certificate(buffer, participant_data, event_data)
            else:  # professional (default)
                doc = self._create_professional_certificate(buffer, participant_data, event_data)
            
            return buffer
            
        except Exception as e:
            logging.error(f"Certificate generation error: {str(e)}")
            raise e
    
    def _create_professional_certificate(self, buffer, participant_data, event_data):
        """Create professional style certificate"""
        doc = SimpleDocTemplate(
            buffer, 
            pagesize=A4,
            topMargin=1*inch,
            bottomMargin=1*inch,
            leftMargin=1*inch,
            rightMargin=1*inch
        )
        
        story = []
        
        # Header with border
        story.append(self._create_header())
        story.append(Spacer(1, 0.5*inch))
        
        # Title
        story.append(Paragraph("CERTIFICATE OF ACHIEVEMENT", self.title_style))
        story.append(Spacer(1, 0.3*inch))
        
        # Recognition text
        story.append(Paragraph("This is to certify that", self.content_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Participant name
        story.append(Paragraph(participant_data['name'], self.name_style))
        story.append(Spacer(1, 0.3*inch))
        
        # Achievement text
        story.append(Paragraph("has successfully completed", self.content_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Event title
        story.append(Paragraph(f"<b>{event_data['title']}</b>", self.content_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Event details
        event_date = event_data['date'].strftime("%B %d, %Y") if hasattr(event_data['date'], 'strftime') else event_data['date']
        location = event_data.get('location', 'Online Event')
        
        story.append(Paragraph(f"held on {event_date}", self.detail_style))
        if location:
            story.append(Paragraph(f"at {location}", self.detail_style))
        
        story.append(Spacer(1, 0.5*inch))
        
        # QR Code section
        qr_section = self._create_qr_section(participant_data, event_data)
        story.extend(qr_section)
        
        # Footer
        story.append(Spacer(1, 0.5*inch))
        story.append(self._create_footer(event_data))
        
        doc.build(story)
        buffer.seek(0)
        return buffer
    
    def _create_elegant_certificate(self, buffer, participant_data, event_data):
        """Create elegant style certificate"""
        doc = SimpleDocTemplate(
            buffer, 
            pagesize=A4,
            topMargin=1.5*inch,
            bottomMargin=1.5*inch,
            leftMargin=1.5*inch,
            rightMargin=1.5*inch
        )
        
        story = []
        
        # Elegant header with decorative elements
        story.append(Paragraph("• • •", self.detail_style))
        story.append(Spacer(1, 0.3*inch))
        
        story.append(Paragraph("CERTIFICATE OF EXCELLENCE", self.title_style))
        story.append(Spacer(1, 0.4*inch))
        
        story.append(Paragraph("is proudly presented to", self.content_style))
        story.append(Spacer(1, 0.3*inch))
        
        # Name with decorative border
        name_border = f"<b>{participant_data['name']}</b>"
        story.append(Paragraph(name_border, self.name_style))
        story.append(Spacer(1, 0.4*inch))
        
        story.append(Paragraph("in recognition of outstanding participation in", self.content_style))
        story.append(Spacer(1, 0.2*inch))
        
        story.append(Paragraph(f"<i>{event_data['title']}</i>", self.content_style))
        story.append(Spacer(1, 0.5*inch))
        
        # QR Code
        qr_section = self._create_qr_section(participant_data, event_data)
        story.extend(qr_section)
        
        story.append(Spacer(1, 0.5*inch))
        story.append(Paragraph("• • •", self.detail_style))
        
        doc.build(story)
        buffer.seek(0)
        return buffer
    
    def _create_modern_certificate(self, buffer, participant_data, event_data):
        """Create modern style certificate"""
        doc = SimpleDocTemplate(
            buffer, 
            pagesize=A4,
            topMargin=1*inch,
            bottomMargin=1*inch,
            leftMargin=1*inch,
            rightMargin=1*inch
        )
        
        story = []
        
        # Modern header
        story.append(Paragraph("ACHIEVEMENT CERTIFICATE", self.title_style))
        story.append(Spacer(1, 0.4*inch))
        
        # Direct approach
        story.append(Paragraph(participant_data['name'], self.name_style))
        story.append(Spacer(1, 0.3*inch))
        
        story.append(Paragraph("has demonstrated exceptional performance in", self.content_style))
        story.append(Spacer(1, 0.2*inch))
        
        story.append(Paragraph(event_data['title'], self.content_style))
        story.append(Spacer(1, 0.2*inch))
        
        event_date = event_data['date'].strftime("%B %Y") if hasattr(event_data['date'], 'strftime') else event_data['date']
        story.append(Paragraph(event_date, self.detail_style))
        story.append(Spacer(1, 0.5*inch))
        
        # Compact QR section
        qr_table = self._create_compact_qr_section(participant_data, event_data)
        story.append(qr_table)
        
        doc.build(story)
        buffer.seek(0)
        return buffer
    
    def _create_header(self):
        """Create certificate header"""
        return Paragraph("", self.styles['Normal'])  # Can be customized with logos
    
    def _create_qr_section(self, participant_data, event_data):
        """Create QR code verification section"""
        section = []
        
        # Generate QR code
        verification_url = f"https://eventeye.com/verify/{participant_data['certificate_id']}"
        qr_buffer = self._generate_qr_code(verification_url)
        
        if qr_buffer:
            qr_image = Image(qr_buffer, width=1.2*inch, height=1.2*inch)
            qr_image.hAlign = 'CENTER'
            section.append(qr_image)
            section.append(Spacer(1, 0.2*inch))
        
        # Verification text
        verify_text = Paragraph("Scan to verify authenticity", self.small_style)
        section.append(verify_text)
        
        return section
    
    def _create_compact_qr_section(self, participant_data, event_data):
        """Create compact QR section for modern template"""
        verification_url = f"https://eventeye.com/verify/{participant_data['certificate_id']}"
        qr_buffer = self._generate_qr_code(verification_url)
        
        data = [
            ['Verification:', Image(qr_buffer, width=0.8*inch, height=0.8*inch) if qr_buffer else ''],
            ['ID:', participant_data['certificate_id']],
            ['Date:', event_data['date'].strftime("%Y-%m-%d") if hasattr(event_data['date'], 'strftime') else event_data['date']]
        ]
        
        table = Table(data, colWidths=[1.5*inch, 3*inch])
        table.setStyle(TableStyle([
            ('FONT', (0, 0), (-1, -1), 'Helvetica', 9),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        return table
    
    def _create_footer(self, event_data):
        """Create certificate footer with signatures"""
        data = [
            ['', '', ''],
            ['____________________', '', '____________________'],
            ['Event Organizer', '', 'EventEye Certifications'],
            [event_data.get('organizer', 'Event Team'), '', 'Verified Digital Certificate']
        ]
        
        table = Table(data, colWidths=[2.5*inch, 1*inch, 2.5*inch])
        table.setStyle(TableStyle([
            ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        return table
    
    def _generate_qr_code(self, data):
        """Generate QR code image"""
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(data)
            qr.make(fit=True)
            
            qr_img = qr.make_image(fill_color="#2C3E50", back_color="white")
            
            # Convert to bytes
            buffer = BytesIO()
            qr_img.save(buffer, format='PNG')
            buffer.seek(0)
            
            return buffer
        except Exception as e:
            logging.error(f"QR code generation error: {e}")
            return None
    
    def batch_generate_certificates(self, participants_data, event_data, template='professional'):
        """Generate multiple certificates at once"""
        certificates = {}
        
        for participant_data in participants_data:
            try:
                certificate_buffer = self.generate_certificate(participant_data, event_data, template)
                certificates[participant_data['email']] = certificate_buffer
            except Exception as e:
                logging.error(f"Failed to generate certificate for {participant_data['email']}: {e}")
                certificates[participant_data['email']] = None
        
        return certificates