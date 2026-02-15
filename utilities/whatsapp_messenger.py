from whatsapp_api_client_python import API
from core.settings import Settings

def send_whatsapp_message(phone_number, message):
    settings = Settings()
    api = API.GreenApi(
        settings.whatsapp_api_instance_id,
        settings.whatsapp_api_token
    )
    api.sending.sendMessage(phone_number, message)

if __name__ == "__main__":
    # Example usage
    recipient_phone_number = "918015623439@c.us"
    message_content = "Hello from the WhatsApp Messenger!"
    send_whatsapp_message(recipient_phone_number, message_content)

    recipient_phone_number = "917204381390@c.us"
    message_content = "Hello from the WhatsApp Messenger!"
    send_whatsapp_message(recipient_phone_number, message_content)
