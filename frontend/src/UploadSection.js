import React from 'react';
import { Box, Button, TextField, Typography } from '@mui/material';

const UploadSection = ({ file, setFile, desc, setDesc, onUpload }) => (
  <Box sx={{ p: 2, border: '1px solid #ccc', borderRadius: 2, mt: 3 }}>
    <Typography variant="h6">📤 Upload File to IPFS</Typography>
    <input
      type="file"
      onChange={(e) => setFile(e.target.files[0] || null)}
      style={{ margin: '10px 0' }}
    />
    {file && <Typography variant="body2">Selected: {file.name}</Typography>}
    <TextField
      label="Description"
      fullWidth
      value={desc}
      onChange={(e) => setDesc(e.target.value)}
      sx={{ mt: 2 }}
    />
    <Button variant="contained" color="primary" sx={{ mt: 2 }} onClick={onUpload}>
      Upload & Store
    </Button>
  </Box>
);

export default UploadSection;
