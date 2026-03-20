/**
 * Компонент списка сообщений.
 * Отображает историю сообщений чата.
 */

import { useEffect, useRef } from 'react';
import './MessageList.css';

export default function MessageList({ messages, loading }) {
  const messagesEndRef = useRef(null);

  // Автопрокрутка к последнему сообщению
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const formatTime = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleTimeString('ru-RU', {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (loading && messages.length === 0) {
    return (
      <div className="message-list-loading">
        <div className="loading-spinner"></div>
        <p>Загрузка сообщений...</p>
      </div>
    );
  }

  if (messages.length === 0) {
    return (
      <div className="message-list-empty">
        <p>Нет сообщений</p>
        <p className="empty-hint">Отправьте первое сообщение, чтобы начать диалог</p>
      </div>
    );
  }

  return (
    <div className="message-list">
      {messages.map((message) => (
        <div
          key={message.id}
          className={`message ${message.role === 'user' ? 'message-user' : 'message-assistant'}`}
        >
          <div className="message-avatar">
            {message.role === 'user' ? '👤' : '🤖'}
          </div>
          <div className="message-content">
            <div className="message-text">{message.content}</div>
            <div className="message-meta">
              <span className="message-time">{formatTime(message.created_at)}</span>
              {message.document_ids && message.document_ids.length > 0 && (
                <span className="message-documents" title="Прикреплённые документы">
                  📎 {message.document_ids.length}
                </span>
              )}
              {message.status === 'pending' && (
                <span className="message-status">⏳ Отправка...</span>
              )}
            </div>
          </div>
        </div>
      ))}
      {loading && (
        <div className="message message-assistant message-loading">
          <div className="message-avatar">🤖</div>
          <div className="message-content">
            <div className="loading-dots">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        </div>
      )}
      <div ref={messagesEndRef} />
    </div>
  );
}
