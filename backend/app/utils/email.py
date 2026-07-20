import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings

def enviar_correo_otp(destinatario: str, codigo: str, nombre_postulante: str = "Postulante"):
    """
    Envía un correo con el código OTP usando SMTP.
    """
    if not settings.smtp_username or not settings.smtp_password:
        print("MOCK CORREO (SMTP NO CONFIGURADO)")
        return
        
    remitente = settings.smtp_username
    asunto = "Código de Verificación - Sistema de Inscripción UNICA"
    
    mensaje = MIMEMultipart()
    mensaje["From"] = f"Admisión UNICA <{remitente}>"
    mensaje["To"] = destinatario
    mensaje["Subject"] = asunto

    html = f"""
    <html>
      <head></head>
      <body style="font-family: Arial, sans-serif; color: #333; max-width: 600px; margin: 0 auto;">
        <div style="background-color: #f8fafc; padding: 30px; border-radius: 12px; border: 1px solid #e2e8f0;">
          <h2 style="color: #0ea5e9; margin-top: 0;">Hola, {nombre_postulante}</h2>
          <p>Has solicitado un código de verificación para poder editar la información y documentos de tu postulación observada.</p>
          <div style="background-color: #fff; padding: 20px; text-align: center; border-radius: 8px; margin: 24px 0; border: 1px dashed #cbd5e1;">
            <p style="font-size: 14px; color: #64748b; margin-bottom: 10px; margin-top: 0 uppercase;">Tu código de verificación es:</p>
            <h1 style="font-size: 36px; letter-spacing: 8px; margin: 0; color: #0f172a;">{codigo}</h1>
          </div>
          <p style="font-size: 14px; color: #64748b;">
            Este código es válido por <strong>10 minutos</strong>. No lo compartas con nadie.
          </p>
          <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;" />
          <p style="font-size: 12px; color: #94a3b8; text-align: center;">
            Comisión Ejecutiva Central de Admisión (CECA) - UNICA<br>
            Este es un correo generado automáticamente. Por favor no responder.
          </p>
        </div>
      </body>
    </html>
    """
    
    mensaje.attach(MIMEText(html, "html"))
    
    try:
        server = smtplib.SMTP(settings.smtp_server, settings.smtp_port)
        server.starttls()
        server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(mensaje)
        server.quit()
        print(f"Correo OTP enviado a {destinatario} exitosamente.")
    except Exception as e:
        print(f"Error al enviar correo SMTP: {e}")

def enviar_correo_observacion(destinatario: str, nombre_postulante: str, documentos_str: str, comentario: str):
    """
    Envía un correo notificando al postulante que tiene documentos observados.
    """
    if not settings.smtp_username or not settings.smtp_password:
        print("MOCK CORREO (SMTP NO CONFIGURADO)")
        return
        
    remitente = settings.smtp_username
    asunto = "Observación en tus Documentos de Inscripción - UNICA"
    
    mensaje = MIMEMultipart()
    mensaje["From"] = f"Admisión UNICA <{remitente}>"
    mensaje["To"] = destinatario
    mensaje["Subject"] = asunto

    html = f"""
    <html>
      <head></head>
      <body style="font-family: Arial, sans-serif; color: #333; max-width: 600px; margin: 0 auto;">
        <div style="background-color: #f8fafc; padding: 30px; border-radius: 12px; border: 1px solid #e2e8f0;">
          <h2 style="color: #ea580c; margin-top: 0;">Atención requerida, {nombre_postulante}</h2>
          <p>La Oficina de Admisión ha revisado tu expediente y ha encontrado observaciones en los siguientes documentos:</p>
          <div style="background-color: #fff; padding: 20px; border-radius: 8px; margin: 24px 0; border: 1px dashed #cbd5e1;">
            <p style="font-weight: bold; margin-top: 0;">Documentos observados:</p>
            <p style="color: #ef4444; margin-bottom: 15px;">{documentos_str}</p>
            
            <p style="font-weight: bold; margin-bottom: 5px;">Detalle de la observación:</p>
            <p style="color: #475569; font-style: italic; background-color: #f1f5f9; padding: 10px; border-radius: 6px;">
              {comentario}
            </p>
          </div>
          <p style="font-size: 14px; color: #334155;">
            Por favor, ingresa a la plataforma web con tu DNI para subsanar estas observaciones subiendo nuevamente los documentos corregidos.
          </p>
          <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;" />
          <p style="font-size: 12px; color: #94a3b8; text-align: center;">
            Comisión Ejecutiva Central de Admisión (CECA) - UNICA<br>
            Este es un correo generado automáticamente. Por favor no responder.
          </p>
        </div>
      </body>
    </html>
    """
    
    mensaje.attach(MIMEText(html, "html"))
    
    try:
        server = smtplib.SMTP(settings.smtp_server, settings.smtp_port)
        server.starttls()
        server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(mensaje)
        server.quit()
        print(f"Correo de observación enviado a {destinatario} exitosamente.")
    except Exception as e:
        print(f"Error al enviar correo de observación SMTP: {e}")
