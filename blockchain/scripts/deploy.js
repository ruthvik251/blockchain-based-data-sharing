// scripts/deploy.js
const hre = require("hardhat");

async function main() {
  const DataShare = await hre.ethers.getContractFactory("DataShareHybridKeys");
  const dataShare = await DataShare.deploy();

  // Wait for contract to be mined
  await dataShare.waitForDeployment();

  // Get the deployed contract address
  const contractAddress = await dataShare.getAddress();

  console.log(`DataShare contract deployed to: ${contractAddress}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

