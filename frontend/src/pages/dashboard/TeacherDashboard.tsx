import React from 'react';
import { Box, Typography, Grid, Card, CardContent, CardActions, Button, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Paper } from '@mui/material';
import { useAuth } from '../../hooks/useAuth';

const TeacherDashboard: React.FC = () => {
  const { user } = useAuth();

  // Mock data for teacher dashboard
  const recentStudentActivity = [
    { id: 1, name: 'John Doe', activity: 'Completed Biology Quiz 1', score: 85, date: '2025-08-15' },
    { id: 2, name: 'Jane Smith', activity: 'Started Chemistry Quiz 2', score: null, date: '2025-08-16' },
    { id: 3, name: 'Mike Johnson', activity: 'Completed Physics Quiz 1', score: 60, date: '2025-08-14' },
  ];

  const classPerformance = [
    { id: 1, className: 'Biology 101', averageScore: 78, studentsCompleted: 15, totalStudents: 20 },
    { id: 2, className: 'Chemistry 101', averageScore: 65, studentsCompleted: 12, totalStudents: 18 },
    { id: 3, className: 'Physics 101', averageScore: 72, studentsCompleted: 10, totalStudents: 15 },
  ];

  const contentStats = [
    { id: 1, title: 'Cell Structure and Function', views: 45, avgScore: 76, difficulty: 'Medium' },
    { id: 2, title: 'Periodic Table', views: 38, avgScore: 62, difficulty: 'Hard' },
    { id: 3, title: 'Newton\'s Laws of Motion', views: 52, avgScore: 81, difficulty: 'Easy' },
  ];

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        Welcome back, {user?.username || 'Teacher'}!
      </Typography>
      
      <Grid container spacing={3}>
        {/* Recent Student Activity */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Recent Student Activity
              </Typography>
              <TableContainer component={Paper}>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Student</TableCell>
                      <TableCell>Activity</TableCell>
                      <TableCell>Score</TableCell>
                      <TableCell>Date</TableCell>
                      <TableCell>Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {recentStudentActivity.map((activity) => (
                      <TableRow key={activity.id}>
                        <TableCell>{activity.name}</TableCell>
                        <TableCell>{activity.activity}</TableCell>
                        <TableCell>{activity.score !== null ? `${activity.score}%` : 'In Progress'}</TableCell>
                        <TableCell>{activity.date}</TableCell>
                        <TableCell>
                          <Button size="small">View Details</Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
            <CardActions>
              <Button size="small">View All Activity</Button>
            </CardActions>
          </Card>
        </Grid>
        
        {/* Class Performance */}
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Class Performance
              </Typography>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Class</TableCell>
                      <TableCell>Avg. Score</TableCell>
                      <TableCell>Completion</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {classPerformance.map((classItem) => (
                      <TableRow key={classItem.id}>
                        <TableCell>{classItem.className}</TableCell>
                        <TableCell>{classItem.averageScore}%</TableCell>
                        <TableCell>
                          {classItem.studentsCompleted}/{classItem.totalStudents} students
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
            <CardActions>
              <Button size="small">View Detailed Reports</Button>
            </CardActions>
          </Card>
        </Grid>
        
        {/* Content Statistics */}
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Content Statistics
              </Typography>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Content</TableCell>
                      <TableCell>Views</TableCell>
                      <TableCell>Avg. Score</TableCell>
                      <TableCell>Difficulty</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {contentStats.map((content) => (
                      <TableRow key={content.id}>
                        <TableCell>{content.title}</TableCell>
                        <TableCell>{content.views}</TableCell>
                        <TableCell>{content.avgScore}%</TableCell>
                        <TableCell>{content.difficulty}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
            <CardActions>
              <Button size="small">Manage Content</Button>
              <Button size="small">Create New Content</Button>
            </CardActions>
          </Card>
        </Grid>
        
        {/* Quick Actions */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Quick Actions
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={6} md={3}>
                  <Button variant="contained" fullWidth>
                    Create Quiz
                  </Button>
                </Grid>
                <Grid item xs={6} md={3}>
                  <Button variant="contained" fullWidth>
                    Upload Content
                  </Button>
                </Grid>
                <Grid item xs={6} md={3}>
                  <Button variant="contained" fullWidth>
                    Student Reports
                  </Button>
                </Grid>
                <Grid item xs={6} md={3}>
                  <Button variant="contained" fullWidth>
                    Manage Classes
                  </Button>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default TeacherDashboard;
