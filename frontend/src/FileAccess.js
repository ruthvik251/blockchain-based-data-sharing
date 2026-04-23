import React from 'react';
import {
  Box,
  Typography,
  Table,
  TableHead,
  TableRow,
  TableCell,
  TableBody,
  Link,
  Select,
  MenuItem,
  Button,
} from '@mui/material';

const FileAccess = ({
  accessible,
  openId,
  setOpenId,
  lookupCid,
  onGetCid,
  onDownload,
  ipfsGateway,
}) => (
  <Box sx={{ p: 2, border: '1px solid #ccc', borderRadius: 2, mt: 3 }}>
    <Typography variant="h6">🔓 Files You Have Access To</Typography>
    {accessible.length === 0 ? (
      <Typography>No access yet.</Typography>
    ) : (
      <Table>
        <TableHead>
          <TableRow>
            <TableCell>ID</TableCell>
            <TableCell>Description</TableCell>
            <TableCell>Link</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {accessible.map((file) => (
            <TableRow key={file.id}>
              <TableCell>{file.id}</TableCell>
              <TableCell>{file.desc}</TableCell>
              <TableCell>
                <Link href={`${ipfsGateway}${file.cid}`} target="_blank" rel="noopener">
                  Open
                </Link>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    )}
    <Box sx={{ mt: 2 }}>
      <Select
        value={openId}
        onChange={(e) => setOpenId(e.target.value)}
        displayEmpty
        fullWidth
      >
        <MenuItem value="">Select File</MenuItem>
        {accessible.map((file) => (
          <MenuItem key={file.id} value={file.id}>
            {file.id} – {file.desc.slice(0, 20)}
          </MenuItem>
        ))}
      </Select>
      <Button variant="contained" color="primary" sx={{ mt: 2 }} onClick={onGetCid}>
        Get CID
      </Button>
      {lookupCid && (
        <Box sx={{ mt: 2 }}>
          <Typography>
            CID:{' '}
            <Link href={`${ipfsGateway}${lookupCid}`} target="_blank" rel="noopener">
              {lookupCid}
            </Link>
          </Typography>
          <Button variant="outlined" color="secondary" sx={{ mt: 1 }} onClick={onDownload}>
            Download
          </Button>
        </Box>
      )}
    </Box>
  </Box>
);

export default FileAccess;
