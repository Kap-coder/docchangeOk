from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

def send_real_time_notification(user, message, notification_type):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"notifications_{user.id}",
        {
            "type": "send_notification",
            "content": {
                "message": message,
                "type": notification_type,
                "unread_count": user.notifications.filter(is_read=False).count()
            }
        }
    )