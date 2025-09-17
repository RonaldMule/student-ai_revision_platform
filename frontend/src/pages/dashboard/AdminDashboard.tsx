import React from 'react';
import { Box, Typography, Grid, Card, CardContent, CardActions, Button, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Paper, Alert } from '@mui/material';
import { useAuth } from '../../hooks/useAuth';

const AdminDashboard: React.FC = () => {
  const { user } = useAuth();

  // Mock data for admin dashboard
  const systemStats = {
    totalUsers: 245,
    activeUsers: 178,
    totalContent: 87,
    totalQuizzes: 132,
    storageUsed: '2.4 GB',
    uptime: '99.8%'
  };

  const recentUsers = [
    { id: 1, name: 'John Doe', email: 'john.doe@example.com', role: 'student', registeredDate: '2025-08-14' },
    { id: 2, name: 'Jane Smith', email: 'jane.smith@example.com', role: 'teacher', registeredDate: '2025-08-15' },
    { id: 3, name: 'Mike Johnson', email: 'mike.johnson@example.com', role: 'student', registeredDate: '2025-08-16' },
  ];

  const systemAlerts = [
    { id: 1, type: 'warning', message: 'Database storage approaching 80% capacity', timestamp: '2025-08-16 14:23' },
    { id: 2, type: 'error', message: 'Failed login attempts from IP 192.168.1.45', timestamp: '2025-08-16 10:15' },
    { id: 3, type: 'info', message: 'System backup completed successfully', timestamp: '2025-08-16 03:00' },
  ];

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom>
        Admin Dashboard
      </Typography>
      <Typography variant="subtitle1" gutterBottom>
        Welcome back, {user?.username || 'Admin'}!
      </Typography>
      
      <Grid container spacing={3}>
        {/* System Statistics */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                System Statistics
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={6} sm={4} md={2}>
                  <Typography variant="body2" color="text.secondary">
                    Total Users
                  </Typography>
                  <Typography variant="h5">{systemStats.totalUsers}</Typography>
                </Grid>
                <Grid item xs={6} sm={4} md={2}>
                  <Typography variant="body2" color="text.secondary">
                    Active Users
                  </Typography>
                  <Typography variant="h5">{systemStats.activeUsers}</Typography>
                </Grid>
                <Grid item xs={6} sm={4} md={2}>
                  <Typography variant="body2" color="text.secondary">
                    Total Content
                  </Typography>
                  <Typography variant="h5">{systemStats.totalContent}</Typography>
                </Grid>
                <Grid item xs={6} sm={4} md={2}>
                  <Typography variant="body2" color="text.secondary">
                    Total Quizzes
                  </Typography>
                  <Typography variant="h5">{systemStats.totalQuizzes}</Typography>
                </Grid>
                <Grid item xs={6} sm={4} md={2}>
                  <Typography variant="body2" color="text.secondary">
                    Storage Used
                  </Typography>
                  <Typography variant="h5">{systemStats.storageUsed}</Typography>
                </Grid>
                <Grid item xs={6} sm={4} md={2}>
                  <Typography variant="body2" color="text.secondary">
                    System Uptime
                  </Typography>
                  <Typography variant="h5">{systemStats.uptime}</Typography>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>
        
        {/* System Alerts */}
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                System Alerts
              </Typography>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                {systemAlerts.map((alert) => (
                  <Alert key={alert.id} severity={alert.type as 'error' | 'warning' | 'info' | 'success'}>
                    <Typography variant="body2">
                      <strong>{alert.timestamp}</strong>: {alert.message}
                    </Typography>
                  </Alert>
                ))}
              </Box>
            </CardContent>
            <CardActions>
              <Button size="small">View All Alerts</Button>
              <Button size="small">System Logs</Button>
            </CardActions>
          </Card>
        </Grid>
        
        {/* Recent Users */}
        <Grid item xs={12} md={6}>
          <Card sx={{ height: '100%' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Recent Users
              </Typography>
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Name</TableCell>
                      <TableCell>Email</TableCell>
                      <TableCell>Role</TableCell>
                      <TableCell>Registered</TableCell>
                      <TableCell>Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {recentUsers.map((user) => (
                      <TableRow key={user.id}>
                        <TableCell>{user.name}</TableCell>
                        <TableCell>{user.email}</TableCell>
                        <TableCell>{user.role}</TableCell>
                        <TableCell>{user.registeredDate}</TableCell>
                        <TableCell>
                          <Button size="small">Edit</Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
            <CardActions>
              <Button size="small">Manage Users</Button>
              <Button size="small">Add User</Button>
            </CardActions>
          </Card>
        </Grid>
        
        {/* Admin Actions */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Admin Actions
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={6} sm={4} md={3}>
                  <Button variant="contained" color="primary" fullWidth>
                    User Management
                  </Button>
                </Grid>
                <Grid item xs={6} sm={4} md={3}>
                  <Button variant="contained" color="primary" fullWidth>
                    Content Management
                  </Button>
                </Grid>
                <Grid item xs={6} sm={4} md={3}>
                  <Button variant="contained" color="primary" fullWidth>
                    System Settings
                  </Button>
                </Grid>
                <Grid item xs={6} sm={4} md={3}>
                  <Button variant="contained" color="primary" fullWidth>
                    Backup & Restore
                  </Button>
                </Grid>
                <Grid item xs={6} sm={4} md={3}>
                  <Button variant="contained" color="error" fullWidth>
                    View Error Logs
                  </Button>
                </Grid>
                <Grid item xs={6} sm={4} md={3}>
                  <Button variant="contained" color="warning" fullWidth>
                    Maintenance Mode
                  </Button>
                </Grid>
                <Grid item xs={6} sm={4} md={3}>
                  <Button variant="contained" color="success" fullWidth>
                    API Status
                  </Button>
                </Grid>
                <Grid item xs={6} sm={4} md={3}>
                  <Button variant="contained" color="info" fullWidth>
                    Analytics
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

export default AdminDashboard;
