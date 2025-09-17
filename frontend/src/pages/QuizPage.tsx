import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Container, Typography, CircularProgress, Alert, Box } from '@mui/material';
import QuizComponent from '../components/Quiz/Quiz';
import { getQuizById, submitQuiz } from '../services/quizService';
import { Quiz } from '../types/quiz';

const QuizPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) {
      setError('Quiz ID is missing.');
      setLoading(false);
      return;
    }

    const fetchQuiz = async () => {
      try {
        const quizData = await getQuizById(id);
        setQuiz(quizData);
      } catch (err) {
        setError('Failed to load quiz. It might not exist.');
      } finally {
        setLoading(false);
      }
    };

    fetchQuiz();
  }, [id]);

  const handleQuizSubmit = async (answers: Record<string, string>) => {
    if (!id) return;
    try {
      const result = await submitQuiz(id, answers);
      navigate(`/quiz/${id}/results`, { state: { result, quizTitle: quiz?.title } });
    } catch (err) {
      setError('Failed to submit quiz. Please try again.');
    }
  };

  if (loading) {
    return <Container sx={{ textAlign: 'center', mt: 8 }}><CircularProgress /></Container>;
  }

  if (error) {
    return <Container><Alert severity="error">{error}</Alert></Container>;
  }

  return (
    <Container maxWidth="md">
      <Box sx={{ my: 4 }}>
        {quiz ? (
          <QuizComponent quiz={quiz} onSubmit={handleQuizSubmit} />
        ) : (
          <Typography>Quiz not found.</Typography>
        )}
      </Box>
    </Container>
  );
};

export default QuizPage;
