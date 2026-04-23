import React from 'react';
import { Box, Typography, Select, MenuItem, TextField, Button } from '@mui/material';

const GrantAccess = ({ files, grantId, setGrantId, grantAddr, setGrantAddr, onGrant }) => (
  <Box sx={{ p: 2, border: '1px solid #ccc', borderRadius: 2, mt: 3 }}>
    <Typography variant="h6">🔑 Grant Access</Typography>
    <Select
      value={grantId}
      onChange={(e) => setGrantId(e.target.value)}
      displayEmpty
      fullWidth
      sx={{ mt: 2 }}
    >
      <MenuItem value="">Select File</MenuItem>
      {files.map((file) => (
        <MenuItem key={file.id} value={file.id}>
          {file.id} – {file.desc.slice(0, 20)}
        </MenuItem>
      ))}
    </Select>
    <TextField
      label="Grantee Address"
      value={grantAddr}
      onChange={(e) => setGrantAddr(e.target.value)}
      fullWidth
      sx={{ mt: 2 }}
    />
    <Button variant="contained" color="primary" sx={{ mt: 2 }} onClick={onGrant}>
      Grant
    </Button>
  </Box>
);

export default GrantAccess;
