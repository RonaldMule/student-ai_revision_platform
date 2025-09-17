import React, { useState, useEffect } from 'react';
import { Container, Typography, CircularProgress, Alert, Pagination } from '@mui/material';
import QuizList from '../components/Quiz/QuizList';
import { Quiz } from '../types/quiz';

// Mock data for demonstration
const mockQuizzes: Quiz[] = [
  { id: '1', title: 'React Fundamentals', description: 'Test your knowledge of React basics.', question_count: 10 },
  { id: '2', title: 'Advanced TypeScript', description: 'Challenge yourself with advanced TypeScript concepts.', question_count: 15 },
  { id: '3', title: 'State Management Patterns', description: 'Compare different state management libraries.', question_count: 12 },
];

const QuizListPage: React.FC = () => {
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);

  useEffect(() => {
    const fetchQuizzes = async () => {
      setLoading(true);
      setError(null);
      try {
        // In a real app, you would fetch this from an API
        // const response = await quizService.getQuizzes({ page });
        // setQuizzes(response.data);
        setTimeout(() => {
          setQuizzes(mockQuizzes);
          setLoading(false);
        }, 1000); // Simulate network delay
      } catch (err) {
        setError('Failed to load quizzes. Please try again later.');
        setLoading(false);
      }
    };

    fetchQuizzes();
  }, [page]);

  const handlePageChange = (_event: React.ChangeEvent<unknown>, page: number) => {
    setPage(page);
  };

  return (
    <Container maxWidth="lg" sx={{ mt: 4 }}>
      <Typography variant="h4" gutterBottom>
        Available Quizzes
      </Typography>
      {loading && <CircularProgress />}
      {error && <Alert severity="error">{error}</Alert>}
      {!loading && !error && (
        <>
          <QuizList quizzes={quizzes} />
          <Pagination count={10} page={page} onChange={handlePageChange} sx={{ mt: 4, display: 'flex', justifyContent: 'center' }} />
        </>
      )}
    </Container>
  );
};

export default QuizListPage;
