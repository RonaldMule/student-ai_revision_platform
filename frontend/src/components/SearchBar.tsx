import { useState } from 'react';
import { TextField, IconButton, InputAdornment, Paper } from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';
import { searchApi, type SearchResponse } from '../services/searchService';

interface SearchBarProps {
  onSearchResults: (results: SearchResponse) => void;
  onSearchStart?: () => void;
}

const SearchBar = ({ onSearchResults, onSearchStart }: SearchBarProps) => {
  const [query, setQuery] = useState('');

  const handleSearch = async (searchQuery: string) => {
    if (!searchQuery.trim()) {
      onSearchResults({ query: '', results: [], total: 0 });
      return;
    }
    if (onSearchStart) {
      onSearchStart();
    }
    try {
      const results = await searchApi(searchQuery);
      onSearchResults(results);
    } catch (error) {
      console.error('Search failed:', error);
      onSearchResults({ query: searchQuery, results: [], total: 0 });
    }
  };

  const handleInputChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    setQuery(event.target.value);
  };

  const handleFormSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    handleSearch(query);
  };

  return (
    <Paper
      component="form"
      onSubmit={handleFormSubmit}
      sx={{ p: '2px 4px', display: 'flex', alignItems: 'center', width: '100%', maxWidth: 500, borderRadius: '50px', boxShadow: 1 }}
    >
      <TextField
        sx={{ ml: 2, flex: 1 }}
        placeholder="Search for topics, questions, or keywords..."
        value={query}
        onChange={handleInputChange}
        variant="standard"
        fullWidth
        InputProps={{
          disableUnderline: true,
          endAdornment: (
            <InputAdornment position="end">
              <IconButton type="submit" sx={{ p: '10px' }} aria-label="search">
                <SearchIcon />
              </IconButton>
            </InputAdornment>
          ),
        }}
      />
    </Paper>
  );
};

export default SearchBar;
