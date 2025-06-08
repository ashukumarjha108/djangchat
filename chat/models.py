from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Chat(models.Model):
    CHAT_TYPES = (
        ('private', 'Private'),
        ('group', 'Group'),
    )
    
    name = models.CharField(max_length=100, blank=True)  # For group chats
    chat_type = models.CharField(max_length=10, choices=CHAT_TYPES, default='private')
    participants = models.ManyToManyField(User, related_name='chats')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        if self.chat_type == 'group':
            return self.name or f"Group {self.id}"
        else:
            # For private chats, show the other participant's name
            participants = list(self.participants.all())
            if len(participants) == 2:
                return f"Chat between {participants[0].username} and {participants[1].username}"
            return f"Private chat {self.id}"
    
    def get_other_participant(self, current_user):
        """For private chats, get the other participant"""
        if self.chat_type == 'private':
            participants = self.participants.exclude(id=current_user.id)
            return participants.first()
        return None
    
    def get_display_name(self, current_user):
        """Get the display name for this chat from current user's perspective"""
        if self.chat_type == 'group':
            return self.name or f"Group {self.id}"
        else:
            other_user = self.get_other_participant(current_user)
            return other_user.username if other_user else "Unknown"
    
    def get_last_message(self):
        """Get the most recent message in this chat"""
        return self.messages.order_by('-timestamp').first()

class Message(models.Model):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['timestamp']
    
    def __str__(self):
        return f"{self.user.username}: {self.content[:50]}"