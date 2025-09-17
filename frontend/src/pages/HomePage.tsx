import { Link } from 'react-router-dom';

const HomePage = () => (
  <div className="p-6">
    <h1 className="text-2xl font-bold mb-6">Welcome to AI Revision Platform</h1>
    <Link to="/quizzes" className="text-blue-600 hover:underline">
      View Quizzes →
    </Link>
  </div>
);

export default HomePage;
