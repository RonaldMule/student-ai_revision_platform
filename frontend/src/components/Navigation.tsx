import React from 'react';
import { Link as RouterLink } from 'react-router-dom';
import { AppBar, Toolbar, Typography, Button, Box } from '@mui/material';
import { useAuth } from '../hooks/useAuth';
import RoleBasedContent from './RoleBasedContent';

const Navigation: React.FC = () => {
  const { user, logout } = useAuth();

  return (
    <AppBar position="static">
      <Toolbar>
        <Typography variant="h6" component={RouterLink} to="/" sx={{ flexGrow: 1, textDecoration: 'none', color: 'inherit' }}>
          AI Revision Platform
        </Typography>
        
        <Box sx={{ display: 'flex', gap: 2 }}>
          {/* Common navigation items for all authenticated users */}
          {user && (
            <>
              <Button color="inherit" component={RouterLink} to="/dashboard">
                Dashboard
              </Button>
              
              {/* Student-specific navigation items */}
              <RoleBasedContent allowedRoles={['student']}>
                <Button color="inherit" component={RouterLink} to="/my-quizzes">
                  My Quizzes
                </Button>
                <Button color="inherit" component={RouterLink} to="/progress">
                  My Progress
                </Button>
              </RoleBasedContent>
              
              {/* Teacher-specific navigation items */}
              <RoleBasedContent allowedRoles={['teacher']}>
                <Button color="inherit" component={RouterLink} to="/students">
                  Students
                </Button>
                <Button color="inherit" component={RouterLink} to="/content-management">
                  Content
                </Button>
                <Button color="inherit" component={RouterLink} to="/quiz-creator">
                  Create Quiz
                </Button>
              </RoleBasedContent>
              
              {/* Admin-specific navigation items */}
              <RoleBasedContent allowedRoles={['admin']}>
                <Button color="inherit" component={RouterLink} to="/users">
                  Users
                </Button>
                <Button color="inherit" component={RouterLink} to="/system-settings">
                  Settings
                </Button>
              </RoleBasedContent>
              
              {/* User profile and logout */}
              <Button color="inherit" component={RouterLink} to="/profile">
                Profile
              </Button>
              <Button color="inherit" onClick={logout}>
                Logout
              </Button>
            </>
          )}
          
          {/* Navigation items for unauthenticated users */}
          {!user && (
            <>
              <Button color="inherit" component={RouterLink} to="/login">
                Login
              </Button>
              <Button color="inherit" component={RouterLink} to="/register">
                Register
              </Button>
            </>
          )}
        </Box>
      </Toolbar>
    </AppBar>
  );
};

export default Navigation;
