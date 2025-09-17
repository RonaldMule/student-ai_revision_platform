import React, { useState } from 'react';
import { Paper, Typography, Button, Box, RadioGroup, FormControlLabel, Radio, FormControl } from '@mui/material';
import type { Quiz, Option } from '../../types/quiz';

interface QuizComponentProps {
  quiz: Quiz;
  onSubmit: (answers: Record<string, string>) => void;
}

const QuizComponent: React.FC<QuizComponentProps> = ({ quiz, onSubmit }) => {
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, string>>({});

  if (!quiz.questions || quiz.questions.length === 0) {
    return <Typography>This quiz has no questions.</Typography>;
  }

  const handleAnswerChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setSelectedAnswers({
      ...selectedAnswers,
      [currentQuestion.id]: event.target.value,
    });
  };

  const handleNext = () => {
    setCurrentQuestionIndex(currentQuestionIndex + 1);
  };

  const handleBack = () => {
    setCurrentQuestionIndex(currentQuestionIndex - 1);
  };

  const handleSubmit = () => {
    onSubmit(selectedAnswers);
  };

  const currentQuestion = quiz.questions[currentQuestionIndex];

  return (
    <Paper elevation={3} sx={{ p: 4, mt: 4 }}>
      <Typography variant="h5" gutterBottom>{quiz.title}</Typography>
      <Typography variant="subtitle1" color="text.secondary">Question {currentQuestionIndex + 1} of {quiz.questions.length}</Typography>
      <Box mt={4}>
        <Typography variant="h6">{currentQuestion.text}</Typography>
        <FormControl component="fieldset" sx={{ mt: 2 }}>
          <RadioGroup
            name={`question-${currentQuestion.id}`}
            value={selectedAnswers[currentQuestion.id] || ''}
            onChange={handleAnswerChange}
          >
            {currentQuestion.options.map((option: Option, index: number) => (
              <FormControlLabel key={option.id} value={option.id} control={<Radio />} label={option.text} />
            ))}
          </RadioGroup>
        </FormControl>
      </Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 4 }}>
        <Button variant="outlined" onClick={handleBack} disabled={currentQuestionIndex === 0}>
          Back
        </Button>
        {currentQuestionIndex < quiz.questions.length - 1 ? (
          <Button variant="contained" onClick={handleNext}>
            Next
          </Button>
        ) : (
          <Button variant="contained" color="primary" onClick={handleSubmit}>
            Submit
          </Button>
        )}
      </Box>
    </Paper>
  );
};

export default QuizComponent;
