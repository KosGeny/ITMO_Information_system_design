/**
 * Компонент списка чатов.
 * Отображает список чатов пользователя с возможностью создания нового и удаления.
 */

import { useState } from 'react';
import { chatsAPI } from '../api';
import './ChatList.css';

export default function ChatList({ chats, currentChatId, onSelectChat, onCreateChat, onDeleteChat, onRefresh }) {
  const [newChatTitle, setNewChatTitle] = useState('');
  const [isCreating, setIsCreating] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!newChatTitle.trim()) return;

    setLoading(true);
    try {
      const response = await onCreateChat(newChatTitle.trim());
      setNewChatTitle('');
      setIsCreating(false);
      return response;
    } catch (error) {
      console.error('Ошибка создания чата:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (e, chatId) => {
    e.stopPropagation();
    if (!confirm('Вы уверены, что хотите удалить этот чат?')) return;

    try {
      await onDeleteChat(chatId);
    } catch (error) {
      console.error('Ошибка удаления чата:', error);
      alert('Не удалось удалить чат');
    }
  };

  return (
    <div className="chatlist-container">
      <div className="chatlist-header">
        <h2>Чаты</h2>
        <button 
          className="new-chat-btn"
          onClick={() => setIsCreating(!isCreating)}
          title="Новый чат"
        >
          +
        </button>
      </div>

      {isCreating && (
        <form onSubmit={handleCreate} className="new-chat-form">
          <input
            type="text"
            value={newChatTitle}
            onChange={(e) => setNewChatTitle(e.target.value)}
            placeholder="Название чата..."
            autoFocus
            disabled={loading}
          />
          <div className="new-chat-actions">
            <button type="submit" disabled={loading || !newChatTitle.trim()}>
              Создать
            </button>
            <button type="button" onClick={() => setIsCreating(false)}>
              Отмена
            </button>
          </div>
        </form>
      )}

      <div className="chatlist">
        {chats.length === 0 ? (
          <div className="chatlist-empty">
            Нет чатов. Создайте новый!
          </div>
        ) : (
          chats.map((chat) => (
            <div
              key={chat.id}
              className={`chat-item ${chat.id === currentChatId ? 'active' : ''}`}
              onClick={() => onSelectChat(chat.id)}
            >
              <span className="chat-title">{chat.title}</span>
              <button
                className="delete-chat-btn"
                onClick={(e) => handleDelete(e, chat.id)}
                title="Удалить чат"
              >
                ×
              </button>
            </div>
          ))
        )}
      </div>

      <button className="refresh-btn" onClick={onRefresh}>
        ↻ Обновить
      </button>
    </div>
  );
}
