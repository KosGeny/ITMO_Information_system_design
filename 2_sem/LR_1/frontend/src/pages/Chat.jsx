/**
 * Главная страница чата.
 * Левая панель: список чатов. Правая панель: сообщения, ввод.
 */

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { chatsAPI, messagesAPI, tasksAPI } from '../api';
import ChatList from '../components/ChatList';
import MessageList from '../components/MessageList';
import MessageInput from '../components/MessageInput';
import { useAuth as useAuthHook } from '../contexts/AuthContext';
import './Chat.css';

export default function Chat() {
  const [chats, setChats] = useState([]);
  const [currentChatId, setCurrentChatId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [messagesLoading, setMessagesLoading] = useState(false);
  const [pollingTasks, setPollingTasks] = useState(new Set());

  const { logout, user } = useAuthHook();
  const navigate = useNavigate();

  // Загрузка списка чатов
  const loadChats = useCallback(async () => {
    try {
      const response = await chatsAPI.getList();
      setChats(response.data.chats || []);
    } catch (error) {
      console.error('Ошибка загрузки чатов:', error);
    }
  }, []);

  // Загрузка сообщений чата
  const loadMessages = useCallback(async (chatId) => {
    if (!chatId) return;

    setMessagesLoading(true);
    try {
      const response = await messagesAPI.getList(chatId);
      setMessages(response.data.messages || []);
    } catch (error) {
      console.error('Ошибка загрузки сообщений:', error);
    } finally {
      setMessagesLoading(false);
    }
  }, []);

  // Initial load
  useEffect(() => {
    loadChats();
  }, [loadChats]);

  // Load messages when chat changes
  useEffect(() => {
    if (currentChatId) {
      loadMessages(currentChatId);
    } else {
      setMessages([]);
    }
  }, [currentChatId, loadMessages]);

  // Polling для задачи
  const pollTask = useCallback(async (taskId, chatId) => {
    if (pollingTasks.has(taskId)) return;

    setPollingTasks(prev => new Set(prev).add(taskId));
    setLoading(true);

    const pollInterval = setInterval(async () => {
      try {
        const response = await tasksAPI.getStatus(taskId);
        const { status, result_message_id } = response.data;

        if (status === 'completed' && result_message_id) {
          clearInterval(pollInterval);
          // Загружаем обновлённый список сообщений
          await loadMessages(chatId);
          setPollingTasks(prev => {
            const next = new Set(prev);
            next.delete(taskId);
            return next;
          });
          setLoading(false);
        } else if (status === 'failed') {
          clearInterval(pollInterval);
          alert('Не удалось получить ответ. Попробуйте ещё раз.');
          setPollingTasks(prev => {
            const next = new Set(prev);
            next.delete(taskId);
            return next;
          });
          setLoading(false);
        }
      } catch (error) {
        console.error('Ошибка polling:', error);
        clearInterval(pollInterval);
        setPollingTasks(prev => {
          const next = new Set(prev);
          next.delete(taskId);
          return next;
        });
        setLoading(false);
      }
    }, 2000); // 2 секунды

    return () => clearInterval(pollInterval);
  }, [pollingTasks, loadMessages]);

  // Создание чата
  const handleCreateChat = async (title) => {
    const response = await chatsAPI.create(title);
    await loadChats();
    setCurrentChatId(response.data.id);
    return response;
  };

  // Удаление чата
  const handleDeleteChat = async (chatId) => {
    await chatsAPI.delete(chatId);
    await loadChats();
    if (currentChatId === chatId) {
      setCurrentChatId(null);
    }
  };

  // Отправка сообщения
  const handleSendMessage = async (content, documentIds = []) => {
    if (!currentChatId) return;

    // Оптимистичное добавление сообщения
    const tempMessage = {
      id: `temp-${Date.now()}`,
      chat_id: currentChatId,
      role: 'user',
      content,
      status: 'pending',
      document_ids: documentIds,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempMessage]);

    // Отправка на сервер
    const response = await messagesAPI.send(currentChatId, content, documentIds);
    const { task_id } = response.data;

    // Запускаем polling
    pollTask(task_id, currentChatId);
  };

  // Выход
  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="chat-page">
      <aside className="chat-sidebar">
        <div className="sidebar-header">
          <h1>LegalAssist AI</h1>
          <div className="user-info">
            <span>{user?.email}</span>
            <button onClick={handleLogout} className="logout-btn">Выйти</button>
          </div>
        </div>
        <ChatList
          chats={chats}
          currentChatId={currentChatId}
          onSelectChat={setCurrentChatId}
          onCreateChat={handleCreateChat}
          onDeleteChat={handleDeleteChat}
          onRefresh={loadChats}
        />
      </aside>

      <main className="chat-main">
        {currentChatId ? (
          <>
            <div className="chat-header">
              <h2>
                {chats.find(c => c.id === currentChatId)?.title || 'Чат'}
              </h2>
            </div>

            <MessageList messages={messages} loading={loading} />

            <MessageInput
              onSend={handleSendMessage}
              disabled={loading}
              chatId={currentChatId}
            />
          </>
        ) : (
          <div className="chat-welcome">
            <h1>LegalAssist AI</h1>
            <p>Выберите чат или создайте новый</p>
          </div>
        )}
      </main>
    </div>
  );
}
