import { Link } from 'react-router-dom';

const NotFoundPage = () => (
  <div className="p-6 text-center">
    <h1 className="text-2xl font-bold mb-4">404 - Page Not Found</h1>
    <p className="text-gray-600 mb-6">The page you are looking for does not exist.</p>
    <Link to="/" className="text-blue-600 hover:underline">
      Go back to the homepage
    </Link>
  </div>
);

export default NotFoundPage;
