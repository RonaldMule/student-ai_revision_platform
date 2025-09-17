// src/App.tsx
import { Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import SearchPage from './pages/SearchPage';
import QuizPage from './pages/QuizPage';
import QuizListPage from './pages/QuizListPage';
import QuizResultPage from './pages/QuizResultPage';
import NotFoundPage from './pages/NotFoundPage';
import LoginPage from './pages/LoginPage';
import UploadPage from './pages/UploadPage';
import ProgressPage from './pages/ProgressPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import UserManagementPage from './pages/UserManagementPage';
import ProtectedRoute from './components/ProtectedRoute';
import { UserRole } from './types/user';

function App() {
  return (
    <Routes>
      {/* Public routes */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      
      {/* Protected routes - require authentication */}
      <Route element={<ProtectedRoute />}>
        <Route path="/" element={<Layout />}>
          <Route index element={<SearchPage />} />
          <Route path="dashboard" element={<DashboardPage />} />
          
          {/* Routes accessible to all authenticated users */}
          <Route path="quizzes" element={<QuizListPage />} />
          <Route path="quizzes/:id" element={<QuizPage />} />
          <Route path="quizzes/:id/results" element={<QuizResultPage />} />
          <Route path="profile" element={<ProgressPage />} />
          
          {/* Student-specific routes */}
          <Route element={<ProtectedRoute allowedRoles={['student']} />}>
            <Route path="my-quizzes" element={<QuizListPage />} />
            <Route path="progress" element={<ProgressPage />} />
          </Route>
          
          {/* Teacher-specific routes */}
          <Route element={<ProtectedRoute allowedRoles={['teacher']} />}>
            <Route path="students" element={<ProgressPage />} />
            <Route path="content-management" element={<UploadPage />} />
            <Route path="quiz-creator" element={<UploadPage />} />
          </Route>
          
          {/* Admin-specific routes */}
          <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
            <Route path="users" element={<UserManagementPage />} />
            <Route path="system-settings" element={<ProgressPage />} />
          </Route>
          
          {/* Upload page - restricted to teachers and admins */}
          <Route element={<ProtectedRoute allowedRoles={['teacher', 'admin']} />}>
            <Route path="upload" element={<UploadPage />} />
          </Route>
        </Route>
      </Route>
      
      {/* Not found route */}
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default App;