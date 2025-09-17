import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { contentApi } from '../services/contentService';
import { taxonomyApi, Subject, Topic } from '../services/taxonomyService';
import { Box, Container, Typography, Button, Card, CardContent, Alert, TextField, Select, MenuItem, FormControl, InputLabel, Checkbox, FormControlLabel } from '@mui/material';
import { styled } from '@mui/material/styles';


const UploadPage = () => {
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [contentType, setContentType] = useState('pdf');
  const [subjectId, setSubjectId] = useState('');
  const [topicIds, setTopicIds] = useState<string[]>([]);
  const [isPublic, setIsPublic] = useState(false);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [topics, setTopics] = useState<Topic[]>([]);

  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [uploadMessage, setUploadMessage] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    const fetchSubjects = async () => {
      try {
        const data = await taxonomyApi.getSubjects();
        setSubjects(data);
      } catch (error) {
        console.error('Failed to fetch subjects:', error);
      }
    };
    fetchSubjects();
  }, []);

  useEffect(() => {
    if (subjectId) {
      const fetchTopics = async () => {
        try {
          const data = await taxonomyApi.getTopics(subjectId);
          setTopics(data);
        } catch (error) {
          console.error('Failed to fetch topics:', error);
        }
      };
      fetchTopics();
    } else {
      setTopics([]);
    }
  }, [subjectId]);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = event.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
      setTitle(selectedFile.name.replace(/\.[^/.]+$/, '')); // Set title from filename without extension
      setUploadStatus('idle');
      setUploadMessage('');
    }
  };

  const handleUpload = async () => {
    if (!file || !title) {
      setUploadStatus('error');
      setUploadMessage('Please select a file and provide a title.');
      return;
    }

    setIsUploading(true);
    setUploadStatus('idle');
    setUploadMessage('');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', title);
    formData.append('description', description);
    formData.append('content_type', contentType);
    formData.append('is_public', String(isPublic));
    if (subjectId) {
      formData.append('subject_id', subjectId);
    }
    topicIds.forEach(id => formData.append('topic_ids', id));

    try {
      const response = await contentApi.uploadFile(formData);
      setUploadStatus('success');
      setUploadMessage(response.message || 'File uploaded successfully!');
      setTimeout(() => navigate('/progress'), 3000);
    } catch (error: any) {
      setUploadStatus('error');
      const errorMessage = error.response?.data?.detail || 'An unexpected error occurred during upload.';
      setUploadMessage(errorMessage);
      console.error('Upload failed:', error);
    } finally {
      setIsUploading(false);
    }
  };

  const VisuallyHiddenInput = styled('input')({
    clip: 'rect(0 0 0 0)',
    clipPath: 'inset(50%)',
    height: 1,
    overflow: 'hidden',
    position: 'absolute',
    bottom: 0,
    left: 0,
    whiteSpace: 'nowrap',
    width: 1,
  });

  return (
    <Container maxWidth="md" sx={{ py: 4 }}>
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Upload Study Materials
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Upload your PDFs, documents, or text files to create quizzes and search through your study materials.
        </Typography>
      </Box>

      <Card variant="outlined">
        <CardContent sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
          <Box>
            <Button component="label" variant="contained" disabled={isUploading}>
              Choose File
              <VisuallyHiddenInput type="file" onChange={handleFileChange} accept=".pdf,.txt,.doc,.docx" />
            </Button>
            {file && (
              <Typography variant="body2" sx={{ mt: 1, display: 'inline', ml: 2 }}>
                Selected: {file.name} ({(file.size / 1024 / 1024).toFixed(2)} MB)
              </Typography>
            )}
          </Box>

          <TextField
            label="Title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            fullWidth
            required
            disabled={isUploading}
          />

          <TextField
            label="Description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            fullWidth
            multiline
            rows={3}
            disabled={isUploading}
          />

          <FormControl fullWidth disabled={isUploading}>
            <InputLabel>Content Type</InputLabel>
            <Select value={contentType} label="Content Type" onChange={(e) => setContentType(e.target.value)}>
              <MenuItem value="pdf">PDF</MenuItem>
              <MenuItem value="text">Text</MenuItem>
              <MenuItem value="docx">Word Document</MenuItem>
            </Select>
          </FormControl>

          <FormControl fullWidth disabled={isUploading}>
            <InputLabel>Subject</InputLabel>
            <Select value={subjectId} label="Subject" onChange={(e) => { setSubjectId(e.target.value); setTopicIds([]); }}>
              {subjects.map(s => <MenuItem key={s.id} value={s.id}>{s.name}</MenuItem>)}
            </Select>
          </FormControl>

          <FormControl fullWidth disabled={isUploading || !subjectId}>
            <InputLabel>Topics</InputLabel>
            <Select
              multiple
              value={topicIds}
              label="Topics"
              onChange={(e) => setTopicIds(typeof e.target.value === 'string' ? e.target.value.split(',') : e.target.value)}
            >
              {topics.map(t => (
                <MenuItem key={t.id} value={t.id}>{t.name}</MenuItem>
              ))}
            </Select>
          </FormControl>

          <FormControlLabel
            control={<Checkbox checked={isPublic} onChange={(e) => setIsPublic(e.target.checked)} disabled={isUploading} />}
            label="Make this content public"
          />

          {uploadMessage && (
            <Alert severity={uploadStatus === 'success' ? 'success' : 'error'}>
              {uploadMessage}
            </Alert>
          )}

          <Button
            variant="contained"
            color="primary"
            onClick={handleUpload}
            disabled={isUploading || !file || !title}
            fullWidth
            sx={{ py: 1.5 }}
          >
            {isUploading ? 'Uploading...' : 'Upload and Process'}
          </Button>
        </CardContent>
      </Card>
    </Container>
  );
};

export default UploadPage;
