import React from 'react';
import UploadForm from '../components/content/UploadForm';

const ContentManagementPage = () => {
  return (
    <div className="container mx-auto p-4">
      <h1 className="text-2xl font-bold mb-4">Content Management</h1>
      <UploadForm />
    </div>
  );
};

export default ContentManagementPage;
