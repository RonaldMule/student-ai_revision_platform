import { useParams, Link } from 'react-router-dom';

const QuizResultPage = () => {
  const { id } = useParams();
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Quiz Results</h1>
      <p>Results for Quiz ID: {id}</p>
      <Link to="/quizzes" className="text-blue-600 hover:underline mt-4 inline-block">
        Back to Quizzes
      </Link>
    </div>
  );
};

export default QuizResultPage;
