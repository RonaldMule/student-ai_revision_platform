import React from 'react';
import { Box, Typography, Grid, Card, CardContent, CardActions, Button, LinearProgress } from '@mui/material';
import { useAuth } from '../../hooks/useAuth';

const StudentDashboard: React.FC = () => {
  const { user } = useAuth();

  // Mock data for student dashboard
  const recentQuizzes = [
    { id: 1, title: 'Biology Quiz 1', score: 85, totalQuestions: 10, completedQuestions: 10 },
    { id: 2, title: 'Chemistry Quiz 2', score: 70, totalQuestions: 15, completedQuestions: 15 },
    { id: 3, title: 'Physics Quiz 1', score: 60, totalQuestions: 20, completedQuestions: 12 },
  ];

  const recommendedContent = [
    { id: 1, title: 'Cell Structure and Function', type: 'Topic', difficulty: 'Medium' },
    { id: 2, title: 'Periodic Table', type: 'Topic', difficulty: 'Hard' },
    { id: 3, title: 'Newton\'s Laws of Motion', type: 'Topic', difficulty: 'Easy' },
  ];

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        Welcome back, {user?.username || 'Student'}!
      </Typography>
      
      <Grid container spacing={3}>
        {/* Recent Quizzes Section */}
        <Grid item xs={12} md={6}>
          <Typography variant="h6" gutterBottom>
            Recent Quizzes
          </Typography>
          {recentQuizzes.map((quiz) => (
            <Card key={quiz.id} sx={{ mb: 2 }}>
              <CardContent>
                <Typography variant="h6">{quiz.title}</Typography>
                <Typography variant="body2" color="text.secondary">
                  Score: {quiz.score}%
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'center', mt: 1 }}>
                  <Box sx={{ width: '100%', mr: 1 }}>
                    <LinearProgress 
                      variant="determinate" 
                      value={(quiz.completedQuestions / quiz.totalQuestions) * 100} 
                      color={quiz.score >= 70 ? "success" : quiz.score >= 50 ? "warning" : "error"}
                    />
                  </Box>
                  <Box sx={{ minWidth: 35 }}>
                    <Typography variant="body2" color="text.secondary">
                      {quiz.completedQuestions}/{quiz.totalQuestions}
                    </Typography>
                  </Box>
                </Box>
              </CardContent>
              <CardActions>
                <Button size="small">Review</Button>
                <Button size="small">Retry</Button>
              </CardActions>
            </Card>
          ))}
          <Button variant="outlined" fullWidth>View All Quizzes</Button>
        </Grid>
        
        {/* Recommended Content Section */}
        <Grid item xs={12} md={6}>
          <Typography variant="h6" gutterBottom>
            Recommended for You
          </Typography>
          {recommendedContent.map((content) => (
            <Card key={content.id} sx={{ mb: 2 }}>
              <CardContent>
                <Typography variant="h6">{content.title}</Typography>
                <Typography variant="body2" color="text.secondary">
                  Type: {content.type} | Difficulty: {content.difficulty}
                </Typography>
              </CardContent>
              <CardActions>
                <Button size="small">Study</Button>
                <Button size="small">Take Quiz</Button>
              </CardActions>
            </Card>
          ))}
          <Button variant="outlined" fullWidth>Explore More Content</Button>
        </Grid>
        
        {/* Progress Summary */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Your Progress Summary
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={4}>
                  <Typography variant="body2" color="text.secondary">
                    Quizzes Completed
                  </Typography>
                  <Typography variant="h5">12</Typography>
                </Grid>
                <Grid item xs={4}>
                  <Typography variant="body2" color="text.secondary">
                    Average Score
                  </Typography>
                  <Typography variant="h5">76%</Typography>
                </Grid>
                <Grid item xs={4}>
                  <Typography variant="body2" color="text.secondary">
                    Topics Mastered
                  </Typography>
                  <Typography variant="h5">5/20</Typography>
                </Grid>
              </Grid>
            </CardContent>
            <CardActions>
              <Button size="small">View Detailed Progress</Button>
            </CardActions>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default StudentDashboard;
