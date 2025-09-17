/**
 * Utility functions for the application
 */

/**
 * Combines class names into a single string
 * @param classes - Array of class names to combine
 * @returns Combined class names as a string
 */
export function cn(...classes: (string | undefined | boolean)[]): string {
  return classes.filter(Boolean).join(' ');
}

/**
 * Formats a date string to a human-readable format
 * @param dateString - Date string to format
 * @returns Formatted date string
 */
export function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

/**
 * Truncates a string to a specified length
 * @param str - String to truncate
 * @param length - Maximum length of the string
 * @returns Truncated string with ellipsis if necessary
 */
export function truncate(str: string, length: number): string {
  if (str.length <= length) return str;
  return `${str.substring(0, length)}...`;
}

/**
 * Generates a random ID
 * @returns A random string ID
 */
export function generateId(): string {
  return Math.random().toString(36).substring(2, 15);
}
