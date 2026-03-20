/**
 * Компонент ввода сообщения.
 * Поле ввода с кнопкой отправки и выбором документов.
 */

import { useState, useRef, useEffect } from 'react';
import { documentsAPI } from '../api';
import './MessageInput.css';

export default function MessageInput({ onSend, disabled, chatId }) {
  const [message, setMessage] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [selectedDocuments, setSelectedDocuments] = useState([]);
  const [availableDocuments, setAvailableDocuments] = useState([]);
  const [showDocPicker, setShowDocPicker] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const textareaRef = useRef(null);
  const fileInputRef = useRef(null);

  // Загрузка доступных документов
  useEffect(() => {
    if (!chatId) return;
    
    const loadDocuments = async () => {
      try {
        const response = await documentsAPI.getList(chatId);
        setAvailableDocuments(response.data.documents || []);
      } catch (error) {
        console.error('Ошибка загрузки документов:', error);
      }
    };
    
    loadDocuments();
  }, [chatId]);

  // Авто-высота textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 200) + 'px';
    }
  }, [message]);

  const handleSubmit = async (e) => {
    e?.preventDefault();
    if (!message.trim() || disabled || isSending) return;

    setIsSending(true);
    try {
      await onSend(message.trim(), selectedDocuments.map(doc => doc.id));
      setMessage('');
      setSelectedDocuments([]);
      setShowDocPicker(false);
    } catch (error) {
      console.error('Ошибка отправки:', error);
    } finally {
      setIsSending(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const toggleDocumentSelection = (doc) => {
    setSelectedDocuments(prev => {
      const exists = prev.find(d => d.id === doc.id);
      if (exists) {
        return prev.filter(d => d.id !== doc.id);
      }
      return [...prev, doc];
    });
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Проверка размера (10 МБ)
    if (file.size > 10 * 1024 * 1024) {
      alert('Файл слишком большой. Максимум 10 МБ');
      return;
    }

    // Проверка типа
    const allowedTypes = ['.pdf', '.docx', '.txt'];
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!allowedTypes.includes(ext)) {
      alert('Неподдерживаемый формат. Разрешены: PDF, DOCX, TXT');
      return;
    }

    setIsUploading(true);
    try {
      const response = await documentsAPI.upload(chatId, file);
      // Добавляем новый документ в доступные и выбираем его
      const newDoc = response.data;
      setAvailableDocuments(prev => [...prev, newDoc]);
      setSelectedDocuments(prev => [...prev, newDoc]);
    } catch (err) {
      console.error('Ошибка загрузки:', err);
      alert(err.response?.data?.detail || 'Ошибка загрузки файла');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const getFileIcon = (filename) => {
    const ext = filename.split('.').pop().toLowerCase();
    if (ext === 'pdf') return '📄';
    if (ext === 'docx') return '📝';
    if (ext === 'txt') return '📃';
    return '📎';
  };

  return (
    <div className="message-input-wrapper">
      {/* Выбранные документы */}
      {selectedDocuments.length > 0 && (
        <div className="selected-documents">
          {selectedDocuments.map(doc => (
            <div key={doc.id} className="selected-document">
              <span className="doc-icon">{getFileIcon(doc.file_name)}</span>
              <span className="doc-name" title={doc.file_name}>
                {doc.file_name.length > 20 ? doc.file_name.slice(0, 20) + '...' : doc.file_name}
              </span>
              <button
                className="doc-remove"
                onClick={() => toggleDocumentSelection(doc)}
                disabled={isSending}
              >
                ×
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Picker документов */}
      {showDocPicker && (
        <div className="document-picker">
          <div className="document-picker-header">
            <span>Выберите документы</span>
            <button onClick={() => setShowDocPicker(false)}>✕</button>
          </div>
          <div className="document-picker-list">
            {availableDocuments.length === 0 ? (
              <div className="document-picker-empty">
                Нет загруженных документов
              </div>
            ) : (
              availableDocuments.map(doc => (
                <div
                  key={doc.id}
                  className={`document-picker-item ${selectedDocuments.find(d => d.id === doc.id) ? 'selected' : ''}`}
                  onClick={() => toggleDocumentSelection(doc)}
                >
                  <span className="doc-icon">{getFileIcon(doc.file_name)}</span>
                  <span className="doc-name">{doc.file_name}</span>
                  {selectedDocuments.find(d => d.id === doc.id) && (
                    <span className="checkmark">✓</span>
                  )}
                </div>
              ))
            )}
          </div>
          <div className="document-picker-upload">
            <label className="upload-button">
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.txt"
                onChange={handleFileUpload}
                disabled={isUploading}
                hidden
              />
              {isUploading ? '↻ Загрузка...' : '+ Загрузить новый документ'}
            </label>
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit} className="message-input-form">
        <div className="message-input-container">
          <button
            type="button"
            className="attach-button"
            onClick={() => setShowDocPicker(!showDocPicker)}
            disabled={disabled || isSending}
            title="Прикрепить документы"
          >
            📎
          </button>
          <textarea
            ref={textareaRef}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Введите сообщение..."
            disabled={disabled || isSending}
            rows={1}
          />
          <button
            type="submit"
            disabled={!message.trim() || disabled || isSending}
            className="send-button"
          >
            {isSending ? '↻' : '➤'}
          </button>
        </div>
        <div className="input-hint">
          Нажмите Enter для отправки, Shift+Enter для новой строки
        </div>
      </form>
    </div>
  );
}
