/**
 * Компонент загрузки документов.
 * Кнопка выбора файла с отображением загруженных документов.
 */

import { useState, useRef } from 'react';
import { documentsAPI } from '../api';
import './DocumentUpload.css';

export default function DocumentUpload({ chatId, onUpload, uploadedDocuments = [] }) {
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState('');
  const fileInputRef = useRef(null);

  const handleFileSelect = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Проверка размера (10 МБ)
    if (file.size > 10 * 1024 * 1024) {
      setError('Файл слишком большой. Максимум 10 МБ');
      return;
    }

    // Проверка типа
    const allowedTypes = ['.pdf', '.docx', '.txt'];
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!allowedTypes.includes(ext)) {
      setError('Неподдерживаемый формат. Разрешены: PDF, DOCX, TXT');
      return;
    }

    setError('');
    setIsUploading(true);

    try {
      const response = await documentsAPI.upload(chatId, file);
      onUpload(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Ошибка загрузки файла');
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleDelete = async (documentId) => {
    if (!confirm('Удалить этот документ?')) return;

    try {
      await documentsAPI.delete(chatId, documentId);
      onUpload(null); // Сигнал об удалении
    } catch (err) {
      setError('Не удалось удалить документ');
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
    <div className="document-upload">
      <div className="document-upload-header">
        <span className="document-title">Документы</span>
        <label className="upload-button">
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={handleFileSelect}
            disabled={isUploading}
            hidden
          />
          {isUploading ? '↻ Загрузка...' : '+ Добавить'}
        </label>
      </div>

      {error && <div className="document-error">{error}</div>}

      {uploadedDocuments.length === 0 ? (
        <div className="document-empty">
          Нет загруженных документов
        </div>
      ) : (
        <div className="document-list">
          {uploadedDocuments.map((doc) => (
            <div key={doc.id} className="document-item">
              <span className="document-icon">{getFileIcon(doc.file_name)}</span>
              <span className="document-name" title={doc.file_name}>
                {doc.file_name.length > 25 
                  ? doc.file_name.slice(0, 25) + '...' 
                  : doc.file_name}
              </span>
              <button
                className="document-delete"
                onClick={() => handleDelete(doc.id)}
                title="Удалить"
              >
                ×
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
