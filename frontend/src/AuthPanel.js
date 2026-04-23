import React from 'react';
import { Box, TextField, Button, Typography } from '@mui/material';

const AuthPanel = ({ email, setEmail, password, setPassword, onLogin, onSignUp }) => (
  <Box sx={{ p: 2, border: '1px solid #ccc', borderRadius: 2 }}>
    <Typography variant="h6">🔐 Login & Wallet Connect</Typography>
    <TextField
      label="Email"
      value={email}
      onChange={(e) => setEmail(e.target.value)}
      fullWidth
      margin="normal"
    />
    <TextField
      label="Password"
      type="password"
      value={password}
      onChange={(e) => setPassword(e.target.value)}
      fullWidth
      margin="normal"
    />
    <Button variant="contained" color="primary" onClick={onLogin} sx={{ mr: 1 }}>
      Login
    </Button>
    <Button variant="outlined" color="secondary" onClick={onSignUp}>
      Sign Up
    </Button>
  </Box>
);

export default AuthPanel;
