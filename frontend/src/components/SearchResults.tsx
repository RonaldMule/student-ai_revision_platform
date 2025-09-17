import type { SearchResultItem } from '../services/searchService';

interface SearchResultsProps {
  results: SearchResultItem[];
  isLoading: boolean;
  query: string;
}

export const SearchResults: React.FC<SearchResultsProps> = ({
  results,
  isLoading,
  query,
}) => {
  if (isLoading) {
    return (
      <div className="flex justify-center items-center py-12">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  if (!query) {
    return (
      <div className="text-center py-12">
        <svg
          className="mx-auto h-12 w-12 text-gray-400"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1}
            d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
          />
        </svg>
        <h3 className="mt-2 text-lg font-medium text-gray-900">Search for study materials</h3>
        <p className="mt-1 text-sm text-gray-500">
          Enter a topic, question, or keyword to find relevant study materials.
        </p>
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="text-center py-12">
        <svg
          className="mx-auto h-12 w-12 text-gray-400"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1}
            d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <h3 className="mt-2 text-lg font-medium text-gray-900">No results found</h3>
        <p className="mt-1 text-sm text-gray-500">
          We couldn't find any study materials matching "{query}".
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="text-sm text-gray-500">
        Found {results.length} result{results.length !== 1 ? 's' : ''} for "{query}"
      </div>
      
      <div className="space-y-4">
        {results.map((result, index) => (
          <div
            key={`${result.id}-${index}`}
            className="bg-white p-4 rounded-lg shadow-sm border border-gray-100 hover:shadow-md transition-shadow duration-200"
          >
            <div className="flex justify-between items-start">
              <div>
                <h3 className="text-lg font-medium text-gray-900 mb-1">
                  {result.title || 'Untitled Document'}
                </h3>
                {result.source && (
                  <p className="text-xs text-gray-500 mb-2">
                    Source: {result.source}
                  </p>
                )}
                <p className="text-gray-700 line-clamp-3">
                  {result.content}
                </p>
              </div>
              {result.score !== undefined && (
                <div className="text-xs px-2 py-1 bg-blue-50 text-blue-700 rounded-full">
                  {Math.round(result.score * 100)}% match
                </div>
              )}
            </div>
            
            {result.metadata && (
              <div className="mt-3 pt-3 border-t border-gray-100">
                <div className="flex flex-wrap gap-2">
                  {Object.entries(result.metadata).map(([key, value]) => (
                    <span
                      key={key}
                      className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800"
                    >
                      {key}: {String(value)}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

export default SearchResults;
