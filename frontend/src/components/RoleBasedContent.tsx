import React from 'react';
import { useAuth } from '../hooks/useAuth';
import { UserRole } from '../types/user';

interface RoleBasedContentProps {
  allowedRoles: UserRole[];
  children: React.ReactNode;
  fallback?: React.ReactNode;
}

/**
 * A component that conditionally renders content based on the user's role.
 * 
 * @param allowedRoles - Array of roles that are allowed to see the content
 * @param children - Content to show if the user has one of the allowed roles
 * @param fallback - Optional content to show if the user doesn't have any of the allowed roles
 */
const RoleBasedContent: React.FC<RoleBasedContentProps> = ({
  allowedRoles,
  children,
  fallback = null
}) => {
  const { user } = useAuth();

  // If there's no user or the user doesn't have a role, show the fallback
  if (!user || !user.role) {
    return <>{fallback}</>;
  }

  // If the user's role is in the allowed roles, show the children
  if (allowedRoles.includes(user.role as UserRole)) {
    return <>{children}</>;
  }

  // Otherwise, show the fallback
  return <>{fallback}</>;
};

export default RoleBasedContent;
