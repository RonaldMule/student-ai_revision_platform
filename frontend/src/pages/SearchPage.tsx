import { useState } from 'react';
import { Container, Typography, Box, Paper, List, ListItem, ListItemText, CircularProgress, Alert } from '@mui/material';
import SearchBar from '../components/SearchBar';
import { type SearchResponse, type SearchResultItem } from '../services/searchService';

const SearchPage = () => {
  const [searchResults, setSearchResults] = useState<SearchResponse | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSearchResults = (results: SearchResponse) => {
    setSearchResults(results);
    setIsSearching(false);
    if (!results || results.results.length === 0) {
        setError('No results found. Try a different search term.');
    } else {
        setError(null);
    }
  };

  const handleSearchStart = () => {
    setIsSearching(true);
    setError(null);
    setSearchResults(null);
  };

  return (
    <Container maxWidth="md" sx={{ my: 4 }}>
      <Box sx={{ textAlign: 'center', mb: 4 }}>
        <Typography variant="h3" component="h1" gutterBottom sx={{ fontWeight: 'bold' }}>
          AI Revision Platform
        </Typography>
        <Typography variant="h6" color="text.secondary">
          Search for topics, concepts, or questions to start learning.
        </Typography>
      </Box>

      <SearchBar onSearchResults={handleSearchResults} onSearchStart={handleSearchStart} />

      <Box sx={{ mt: 4 }}>
        {isSearching && (
          <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
            <CircularProgress />
          </Box>
        )}
        {error && !isSearching && (
            <Alert severity="info" sx={{ mt: 2 }}>{error}</Alert>
        )}
        {searchResults && searchResults.results.length > 0 && (
          <Paper elevation={2} sx={{ p: 2 }}>
            <Typography variant="h6" component="h2" gutterBottom>
              Search Results for "{searchResults.query}"
            </Typography>
            <List>
              {searchResults.results.map((item: SearchResultItem) => (
                <ListItem key={item.id} divider>
                  <ListItemText
                    primary={item.title}
                    secondary={
                      <>
                        <Typography component="span" variant="body2" color="text.primary">
                          {item.content}
                        </Typography>
                        <br />
                        <Typography component="span" variant="caption" color="text.secondary">
                          Source: {item.source}
                        </Typography>
                      </>
                    }
                  />
                </ListItem>
              ))}
            </List>
          </Paper>
        )}
      </Box>
    </Container>
  );
};

export default SearchPage;
