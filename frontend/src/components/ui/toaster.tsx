import { useEffect, useState } from 'react';
interface ToastType {
  id: string;
  message: string;
  type: 'success' | 'error' | 'warning' | 'info';
  duration?: number;
}

interface ToastProps {
  toast: ToastType;
  onDismiss: (id: string) => void;
}

export const Toast = ({ toast, onDismiss }: ToastProps) => {
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    // Fade in
    setIsVisible(true);

    // Auto-dismiss after delay
    const timer = setTimeout(() => {
      setIsVisible(false);
      // Allow for fade out animation before removing
      setTimeout(() => onDismiss(toast.id), 300);
    }, toast.duration || 5000);

    return () => clearTimeout(timer);
  }, [toast, onDismiss]);

  const getToastStyles = (type: ToastType['type']) => {
    const baseStyles = 'p-4 rounded-lg shadow-lg mb-2 transition-all duration-300 transform';
    const typeStyles = {
      success: 'bg-green-100 text-green-800 border-l-4 border-green-500',
      error: 'bg-red-100 text-red-800 border-l-4 border-red-500',
      warning: 'bg-yellow-100 text-yellow-800 border-l-4 border-yellow-500',
      info: 'bg-blue-100 text-blue-800 border-l-4 border-blue-500',
    };

    return `${baseStyles} ${typeStyles[type] || typeStyles.info} ${
      isVisible ? 'translate-x-0 opacity-100' : 'translate-x-full opacity-0'
    }`;
  };

  return (
    <div className={getToastStyles(toast.type)}>
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium">{toast.message}</p>
        </div>
        <button
          onClick={() => onDismiss(toast.id)}
          className="ml-4 text-gray-500 hover:text-gray-700 focus:outline-none"
          aria-label="Dismiss toast"
        >
          ✕
        </button>
      </div>
    </div>
  );
};

export const Toaster = () => {
  const [toasts, setToasts] = useState<ToastType[]>([]);

  const addToast = (toast: Omit<ToastType, 'id'>) => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { ...toast, id }]);
  };

  const removeToast = (id: string) => {
    setToasts((prev) => prev.filter((toast) => toast.id !== id));
  };

  // Expose addToast globally for easy access
  useEffect(() => {
    // @ts-ignore - Adding to window for global access
    window.toast = (message: string, options: Omit<ToastType, 'id' | 'message'> = { type: 'info' }) => {
      addToast({ message, ...options });
    };
  }, []);

  return (
    <div className="fixed bottom-4 right-4 z-50 w-80">
      {toasts.map((toast) => (
        <Toast key={toast.id} toast={toast} onDismiss={removeToast} />
      ))}
    </div>
  );
};

// Type definition for the toast function
declare global {
  interface Window {
    toast: (message: string, options?: Omit<ToastType, 'id' | 'message'>) => void;
  }
}
