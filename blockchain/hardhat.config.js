require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config();

function parsePrivateKeys(rawValue) {
  return (rawValue || "")
    .split(",")
    .map((key) => key.trim())
    .filter(Boolean);
}

const ganacheAccounts = parsePrivateKeys(process.env.GANACHE_PRIVATE_KEYS);
const ganacheNetwork = {
  url: process.env.GANACHE_URL || "http://127.0.0.1:7545",
};

if (ganacheAccounts.length) {
  ganacheNetwork.accounts = ganacheAccounts;
}

module.exports = {
  solidity: "0.8.28",
  networks: {
    ganache: ganacheNetwork,
  }
};



