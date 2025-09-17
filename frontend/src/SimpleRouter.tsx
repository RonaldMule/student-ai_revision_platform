import { Routes, Route } from 'react-router-dom';
import HomePage from './pages/HomePage';
import QuizListPage from './pages/QuizListPage';
import QuizPage from './pages/QuizPage';
import QuizResultPage from './pages/QuizResultPage';
import UploadPage from './pages/UploadPage';
import ProgressPage from './pages/ProgressPage';
import NotFoundPage from './pages/NotFoundPage';
import MUIDemoPage from './components/MUIDemoPage';

const SimpleRouter = () => {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/quizzes" element={<QuizListPage />} />
      <Route path="/quiz/:id" element={<QuizPage />} />
      <Route path="/quiz-result/:id" element={<QuizResultPage />} />
      <Route path="/upload" element={<UploadPage />} />
      <Route path="/progress" element={<ProgressPage />} />
      <Route path="/mui-demo" element={<MUIDemoPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
};

export default SimpleRouter;
