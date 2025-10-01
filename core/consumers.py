from django.utils import timezone
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser
import json

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.groupe_id = self.scope['url_route']['kwargs']['groupe_id']
        self.room_group_name = f'chat_{self.groupe_id}'

        if self.scope["user"] == AnonymousUser():
            await self.close()
        else:
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        if 'message' not in text_data_json:
            return
        message = text_data_json['message']
        user = self.scope['user']
        
        # Sauvegarde du message
        from .models import Message
        message_obj = await Message.objects.acreate(
            groupe_id=self.groupe_id,
            auteur=user,
            contenu=message,
            date=timezone.now()
        )

        # Création des notifications
        from .models import Notification
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        membres_ids = [
            user.id 
            async for user in User.objects.filter(
                groupes_repetition__id=self.groupe_id
            ).exclude(
                id=user.id
            )
        ]
        
        # Création des notifications (version asynchrone)
        notifications = [
            Notification(
                user_id=user_id,
                groupe_id=self.groupe_id,
                message=f"Nouveau message dans le groupe",
                notification_type='message'
            )
            for user_id in membres_ids
        ]
        
        if notifications:
            await Notification.objects.abulk_create(notifications)

        
        # Envoi du message à tout le groupe
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message,
                'username': user.username,
                'timestamp': str(timezone.now())
            }
        )


    async def chat_message(self, event):
        message = event['message']
        username = event['username']

        await self.send(text_data=json.dumps({
            'message': message,
            'username': username
        }))