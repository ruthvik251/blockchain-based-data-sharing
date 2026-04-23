import React, { useState } from 'react';
import { Box, TextField, Button, Typography } from '@mui/material';

const DownloadFile = () => {
  const [cid, setCid] = useState('');

  const handleDownload = async () => {
    // Implement download logic here
    alert('File downloaded!');
  };

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h5">Download File</Typography>
      <TextField
        label="CID"
        value={cid}
        onChange={(e) => setCid(e.target.value)}
        fullWidth
        margin="normal"
      />
      <Button variant="contained" onClick={handleDownload}>Download</Button>
    </Box>
  );
};

export default DownloadFile;
