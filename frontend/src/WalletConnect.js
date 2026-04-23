import React from 'react';
import { Box, Button, Typography } from '@mui/material';

const WalletConnect = ({ wallet, onConnect }) => (
  <Box sx={{ p: 2, border: '1px solid #ccc', borderRadius: 2, mt: 2 }}>
    <Typography variant="h6">🔗 Wallet Connection</Typography>
    {wallet ? (
      <Typography variant="body1">Connected Wallet: {wallet}</Typography>
    ) : (
      <Button variant="contained" color="primary" onClick={onConnect}>
        Connect MetaMask
      </Button>
    )}
  </Box>
);

export default WalletConnect;
