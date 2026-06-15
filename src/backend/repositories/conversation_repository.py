#conversation_repository.py
#Esto es para guardar de manera temporal la conversación
#Se cambiará más tarde por la base de datos real

from models.conversation import Conversation

#BASE DE DATOS TEMPORAL
#Se cambiará más tarde por la base de datos real
memory = {}

class ConversationRepository:
    def get(self, user_id:str):
        if user_id not in memory:
           memory[user_id] = Conversation(user_id)
        return memory[user_id]

    def save(self, conversation:Conversation):
        memory[conversation.user_id] = conversation