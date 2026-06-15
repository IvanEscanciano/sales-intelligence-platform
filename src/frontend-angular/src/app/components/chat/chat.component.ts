import { Component, ElementRef, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ChatService } from '../service/chat';



//interface
interface Message {
  text: string,
  isUser: boolean,
}


@Component({
  selector: 'app-chat',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.css',
})
export class ChatComponent {
  @ViewChild('chatMessages') chatMessages!: ElementRef;

  private readonly initialMessage = '¡Hola! Soy SIP Bot. ¿Sobre qué quieres hablar hoy?';

  messages: Message[]=[];
  inputText: string = '';
  isTyping: boolean =false;
  consentAceptado: boolean= false;

  constructor(private chatService: ChatService){}

  aceptarConsentimiento(){
    this.consentAceptado=true;
  }

  sendMessage() {
    if(!this.consentAceptado) return;
    const text = this.inputText.trim()
    if(!text) return;

    //mensaje del usuario
    this.messages.push({ text, isUser: true});
    this.inputText= '';
    this.isTyping= true;
    this.scrollToBottom();

    //llamada al backend
    this.chatService.sendMessage(text).subscribe({
      next: (res) => {
        this.isTyping = false;
        this.messages.push({ text: res.reply, isUser: false })
        this.scrollToBottom();

        if (res.close_chat) {
          this.closeAndResetChat();
        }
      },
      error: () =>{
        this.isTyping=false;
        this.messages.push({
          text: 'Ahora mismo no puedo conectar con SIP Bot. Revisa que FastAPI siga activo en el puerto 8000.',
          isUser: false
        });
      }
    });
  }

  //respuestas de prueba
  generateResponse(text: string): string{
    const t = text.toLowerCase()
    if(t.includes('hola')) return '¡Hola! Puedo orientarte sobre DAM, Administración y Finanzas o Asistente Bucodental.'
    if(t.includes('precio')) return 'Puedes consultar los precios en la web del centro';
    return 'Entendido, ¿Puedes darme más detalles?';
  }

  closeAndResetChat(){
    setTimeout(() =>{
      this.isOpen = false;
      this.messages = [];
      this.inputText = '';
      this.isTyping = false;
      this.chatService.resetSession();
    }, 1500);
  }

  onKeyPress(event: KeyboardEvent){
    if(event.key === 'Enter') {
      event.preventDefault();
      this.sendMessage();
    }
  }

  scrollToBottom(){
    setTimeout(() =>{
      const el = this.chatMessages?.nativeElement;
      if (el) el.scrollTop = el.scrollHeight;
    }, 50);
  }

  isOpen: boolean = false;
  toggleChat(){
    this.isOpen = !this.isOpen;
    if (this.isOpen && this.messages.length === 0) {
      setTimeout(() => {
        this.messages.push({
          text: this.initialMessage,
          isUser: false
        });
        this.scrollToBottom();
      }, 500);
    }
  }


}
