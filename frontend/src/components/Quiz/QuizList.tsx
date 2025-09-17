import React from 'react';
import { List, ListItem, ListItemText, Paper, Typography } from '@mui/material';
import { Link } from 'react-router-dom';
import { Quiz } from 'types/quiz';

interface QuizListProps {
  quizzes: Quiz[];
}

const QuizList: React.FC<QuizListProps> = ({ quizzes }) => {
  if (quizzes.length === 0) {
    return <Typography>No quizzes available.</Typography>;
  }

  return (
    <Paper elevation={2} sx={{ mt: 2 }}>
      <List>
        {quizzes.map((quiz) => (
          <ListItem key={quiz.id} button component={Link} to={`/quiz/${quiz.id}`}>
            <ListItemText primary={quiz.title} secondary={quiz.description} />
          </ListItem>
        ))}
      </List>
    </Paper>
  );
};

export default QuizList;
