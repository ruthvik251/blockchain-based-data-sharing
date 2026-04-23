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
} from '@mui/material';

const MyFiles = ({ files, ipfsGateway }) => (
  <Box sx={{ p: 2, border: '1px solid #ccc', borderRadius: 2, mt: 3 }}>
    <Typography variant="h6">📁 My Files</Typography>
    {files.length === 0 ? (
      <Typography>No files yet.</Typography>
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
          {files.map((file) => (
            <TableRow key={file.id}>
              <TableCell>{file.id}</TableCell>
              <TableCell>{file.desc}</TableCell>
              <TableCell>
                <Link href={`${ipfsGateway}${file.cid}`} target="_blank" rel="noopener">
                  View
                </Link>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    )}
  </Box>
);

export default MyFiles;
