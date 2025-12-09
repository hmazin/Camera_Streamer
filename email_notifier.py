#!/usr/bin/env python3
"""
Email Notification Module
Sends email notifications when events are detected.
"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from datetime import datetime
import os
import cv2
import io


class EmailNotifier:
    """Handles email notifications for camera events."""
    
    def __init__(self, smtp_server=None, smtp_port=587, sender_email=None,
                 sender_password=None, admin_email=None, enable_notifications=False):
        """
        Initialize email notifier.
        
        Args:
            smtp_server (str): SMTP server address (e.g., 'smtp.gmail.com')
            smtp_port (int): SMTP server port (default: 587)
            sender_email (str): Email address to send from
            sender_password (str): Password or app password for sender email
            admin_email (str): Admin email address to send notifications to
            enable_notifications (bool): Whether to enable email notifications
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.admin_email = admin_email
        self.enabled = enable_notifications and all([
            smtp_server, sender_email, sender_password, admin_email
        ])
    
    def send_notification(self, subject, message, image_frame=None):
        """
        Send email notification.
        
        Args:
            subject (str): Email subject
            message (str): Email message body
            image_frame (numpy array, optional): Frame image to attach
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = self.admin_email
            msg['Subject'] = subject
            
            # Add message body
            msg.attach(MIMEText(message, 'plain'))
            
            # Attach image if provided
            if image_frame is not None:
                try:
                    # Convert frame to JPEG
                    _, buffer = cv2.imencode('.jpg', image_frame)
                    image_bytes = buffer.tobytes()
                    
                    image_attachment = MIMEImage(image_bytes)
                    image_attachment.add_header(
                        'Content-Disposition',
                        'attachment',
                        filename=f'detection_{datetime.now().strftime("%Y%m%d_%H%M%S")}.jpg'
                    )
                    msg.attach(image_attachment)
                except Exception as e:
                    print(f"Warning: Could not attach image to email: {e}")
            
            # Create secure connection and send email
            context = ssl.create_default_context()
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls(context=context)
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            
            print(f"Email notification sent successfully to {self.admin_email}")
            return True
            
        except smtplib.SMTPAuthenticationError:
            print("Error: Email authentication failed. Check your email and password.")
            return False
        except smtplib.SMTPException as e:
            print(f"Error: SMTP error occurred: {e}")
            return False
        except Exception as e:
            print(f"Error: Failed to send email notification: {e}")
            return False
    
    def notify_person_detected(self, person_count, frame=None):
        """
        Send notification when person is detected.
        
        Args:
            person_count (int): Number of persons detected
            frame (numpy array, optional): Frame image
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        subject = f"Person Detected - {timestamp}"
        message = f"""
Person Detection Alert

Time: {timestamp}
Persons Detected: {person_count}

A person has been detected in the camera view.
"""
        return self.send_notification(subject, message, frame)
    
    def notify_recording_started(self, event_type, filename, frame=None):
        """
        Send notification when recording starts.
        
        Args:
            event_type (str): Type of event (e.g., "Person", "Person with Cup")
            filename (str): Name of the recording file
            frame (numpy array, optional): Frame image
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        subject = f"{event_type} Recording Started - {timestamp}"
        message = f"""
Recording Started Alert

Time: {timestamp}
Event Type: {event_type}
Recording File: {filename}

Recording has started automatically.
"""
        return self.send_notification(subject, message, frame)
    
    def notify_recording_stopped(self, event_type, filename, duration, frame_count, frame=None):
        """
        Send notification when recording stops.
        
        Args:
            event_type (str): Type of event
            filename (str): Name of the recording file
            duration (float): Recording duration in seconds
            frame_count (int): Number of frames recorded
            frame (numpy array, optional): Frame image
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        subject = f"{event_type} Recording Completed - {timestamp}"
        message = f"""
Recording Completed

Time: {timestamp}
Event Type: {event_type}
Recording File: {filename}
Duration: {duration:.1f} seconds
Frames: {frame_count}

Recording has been completed and saved.
"""
        return self.send_notification(subject, message, frame)
    
    def notify_person_with_cup(self, frame=None):
        """
        Send notification when person with cup is detected.
        
        Args:
            frame (numpy array, optional): Frame image
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        subject = f"Person with Cup Detected - {timestamp}"
        message = f"""
Person with Cup Detection Alert

Time: {timestamp}

A person holding a cup has been detected in the camera view.
Recording has started automatically.
"""
        return self.send_notification(subject, message, frame)


def load_email_config(config_file="email_config.txt"):
    """
    Load email configuration from file.
    
    Args:
        config_file (str): Path to configuration file
    
    Returns:
        dict: Configuration dictionary
    """
    config = {
        'smtp_server': '',
        'smtp_port': 587,
        'sender_email': '',
        'sender_password': '',
        'admin_email': '',
        'enable_notifications': False
    }
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    if '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        if key == 'smtp_server':
                            config['smtp_server'] = value
                        elif key == 'smtp_port':
                            config['smtp_port'] = int(value)
                        elif key == 'sender_email':
                            config['sender_email'] = value
                        elif key == 'sender_password':
                            config['sender_password'] = value
                        elif key == 'admin_email':
                            config['admin_email'] = value
                        elif key == 'enable_notifications':
                            config['enable_notifications'] = value.lower() == 'true'
        except Exception as e:
            print(f"Warning: Could not load email config: {e}")
    
    return config


def save_email_config(config, config_file="email_config.txt"):
    """
    Save email configuration to file.
    
    Args:
        config (dict): Configuration dictionary
        config_file (str): Path to configuration file
    """
    try:
        with open(config_file, 'w') as f:
            f.write("# Email Notification Configuration\n")
            f.write("# SMTP Settings\n")
            f.write(f"smtp_server={config.get('smtp_server', '')}\n")
            f.write(f"smtp_port={config.get('smtp_port', 587)}\n")
            f.write(f"\n# Email Account\n")
            f.write(f"sender_email={config.get('sender_email', '')}\n")
            f.write(f"sender_password={config.get('sender_password', '')}\n")
            f.write(f"admin_email={config.get('admin_email', '')}\n")
            f.write(f"\n# Enable/Disable\n")
            f.write(f"enable_notifications={config.get('enable_notifications', False)}\n")
        return True
    except Exception as e:
        print(f"Error: Could not save email config: {e}")
        return False

