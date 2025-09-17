import React from 'react';
import { Box, CircularProgress } from '@mui/material';
import { useAuth } from '../hooks/useAuth';
import StudentDashboard from './dashboard/StudentDashboard';
import TeacherDashboard from './dashboard/TeacherDashboard';
import AdminDashboard from './dashboard/AdminDashboard';
import { UserRole } from '../types/user';

const DashboardPage: React.FC = () => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <CircularProgress />
      </Box>
    );
  }

  if (!user) {
    // User is not authenticated, this should be handled by a route guard
    // but we'll add this check as a fallback
    return null;
  }

  // Render the appropriate dashboard based on the user's role
  switch (user.role as UserRole) {
    case 'student':
      return <StudentDashboard />;
    case 'teacher':
      return <TeacherDashboard />;
    case 'admin':
      return <AdminDashboard />;
    default:
      // Fallback to student dashboard if role is not recognized
      return <StudentDashboard />;
  }
};

export default DashboardPage;
