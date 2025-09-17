import { useState } from 'react';
import {
  Box,
  Container,
  Typography,
  Card,
  CardContent,
  CardActions,
  Button,
  Grid,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Avatar,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Divider,
} from '@mui/material';
import SchoolIcon from '@mui/icons-material/School';
import SearchIcon from '@mui/icons-material/Search';
import QuizIcon from '@mui/icons-material/Quiz';

const MUIDemoPage = () => {
  const [selectedSubject, setSelectedSubject] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const handleSearch = () => {
    alert(`Searching for: ${searchQuery} in ${selectedSubject || 'all subjects'}`);
  };

  const subjects = ['Mathematics', 'Physics', 'Chemistry', 'Biology'];
  const recentQuizzes = [
    { id: 1, title: 'Algebra Fundamentals', subject: 'Mathematics', score: 85 },
    { id: 2, title: 'Newton\'s Laws of Motion', subject: 'Physics', score: 92 },
    { id: 3, title: 'Organic Chemistry Basics', subject: 'Chemistry', score: 78 },
  ];

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      {/* Hero Section */}
      <Box sx={{ textAlign: 'center', mb: 6 }}>
        <Typography variant="h2" component="h1" gutterBottom>
          Welcome to AI Revision Platform
        </Typography>
        <Typography variant="h5" color="text.secondary" paragraph>
          Your personalized learning companion powered by AI.
          Master your subjects with intelligent quizzes and track your progress.
        </Typography>
        <Box sx={{ mt: 4 }}>
          <Button variant="contained" color="primary" size="large" sx={{ mr: 2 }}>
            Get Started
          </Button>
          <Button variant="outlined" color="primary" size="large">
            Learn More
          </Button>
        </Box>
      </Box>

      {/* Search Section */}
      <Card sx={{ mb: 6, p: 2 }}>
        <CardContent>
          <Typography variant="h4" component="h2" gutterBottom>
            <SearchIcon sx={{ verticalAlign: 'middle', mr: 1 }} />
            Search & Practice
          </Typography>
          <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
            Find specific topics or concepts across all your subjects.
          </Typography>
          
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={8}>
              <TextField
                fullWidth
                label="Search for topics, concepts, or keywords"
                variant="outlined"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </Grid>
            <Grid item xs={6} md={3}>
              <FormControl fullWidth>
                <InputLabel id="subject-select-label">Subject</InputLabel>
                <Select
                  labelId="subject-select-label"
                  value={selectedSubject}
                  label="Subject"
                  onChange={(e) => setSelectedSubject(e.target.value as string)}
                >
                  <MenuItem value=""><em>All Subjects</em></MenuItem>
                  {subjects.map((subject) => (
                    <MenuItem key={subject} value={subject}>{subject}</MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={6} md={1}>
              <Button 
                variant="contained" 
                color="primary" 
                fullWidth
                onClick={handleSearch}
              >
                Search
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Recent Activity Section */}
      <Grid container spacing={4}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h5" component="h3" gutterBottom>
                <QuizIcon sx={{ verticalAlign: 'middle', mr: 1 }} />
                Recent Quizzes
              </Typography>
              <List>
                {recentQuizzes.map((quiz) => (
                  <Box key={quiz.id}>
                    <ListItem>
                      <ListItemAvatar>
                        <Avatar>
                          <SchoolIcon />
                        </Avatar>
                      </ListItemAvatar>
                      <ListItemText 
                        primary={quiz.title} 
                        secondary={`Subject: ${quiz.subject}`} 
                      />
                      <Chip 
                        label={`${quiz.score}%`} 
                        color={quiz.score > 80 ? 'success' : 'warning'} 
                        variant="outlined"
                      />
                    </ListItem>
                    <Divider variant="inset" component="li" />
                  </Box>
                ))}
              </List>
            </CardContent>
            <CardActions>
              <Button size="small" color="primary">
                View All Quizzes
              </Button>
            </CardActions>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h5" component="h3" gutterBottom>
                <SchoolIcon sx={{ verticalAlign: 'middle', mr: 1 }} />
                Mastery Progress
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Track your understanding of key topics.
              </Typography>
              <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
                <Typography variant="h4" color="primary">
                  72% Overall Mastery
                </Typography>
              </Box>
              <Box sx={{ textAlign: 'center' }}>
                <Button variant="contained" color="secondary">
                  Review Weak Areas
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Container>
  );
};

export default MUIDemoPage;
