// SPDX-License-Identifier: UNLICENSED
pragma solidity ^0.8.28;

/**
 * DataShareHybridKeys
 * ───────────────────
 * ‣ Each user may store ONE PEM-encoded RSA public key on-chain.
 * ‣ uploadEncryptedFile() is blocked until the caller has set a key.
 * ‣ All encrypted-file logic is the same as before (AES-key shards per user).
 */
contract DataShareHybridKeys {
    /* ───────────── user → RSA public key ───────────── */
    mapping(address => string) public userPubKey;

    function setMyPublicKey(string calldata pem) external {
        require(bytes(pem).length > 0, "empty PEM");
        userPubKey[msg.sender] = pem;
    }

    modifier hasKey() {
        require(bytes(userPubKey[msg.sender]).length != 0, "No RSA key on-chain");
        _;
    }

    /* ───────────── encrypted-file logic (unchanged) ───────────── */
    struct FileMeta {
        string  cid;
        string  description;
        string  filename;
        address uploader;
        bool    deleted;
    }

    FileMeta[] public files;                                   // id ⇒ meta
    mapping(uint256 => mapping(address => bytes)) private encKey; // id ⇒ user ⇒ wrapped AES key
    uint256 public fileCount;

    event FileUploaded(uint256 id, address uploader, string cid);
    event EncryptedKeyStored(uint256 id, address user);

    function uploadEncryptedFile(
        string calldata cid,
        string calldata description,
        string calldata filename,
        address[] calldata recipients,
        bytes[]   calldata encKeys
    ) external hasKey {
        require(recipients.length == encKeys.length && recipients.length > 0,
                "Bad recipients/keys");

        uint256 id = fileCount++;
        files.push(FileMeta(cid, description, filename, msg.sender, false));

        for (uint256 i; i < recipients.length; i++) {
            encKey[id][recipients[i]] = encKeys[i];
            emit EncryptedKeyStored(id, recipients[i]);
        }
        emit FileUploaded(id, msg.sender, cid);
    }

    function grantEncryptedKey(uint256 id, address user, bytes calldata blob) external {
        require(files[id].uploader == msg.sender, "Not uploader");
        encKey[id][user] = blob;
        emit EncryptedKeyStored(id, user);
    }

    function getMyEncryptedKey(uint256 id) external view returns (bytes memory) {
        bytes storage b = encKey[id][msg.sender];
        require(b.length != 0, "No key shard");
        return b;
    }

    /* helpers */
    function getFileMeta(uint256 id)
        external view
        returns (string memory cid,string memory desc,string memory fname,address up)
    { FileMeta storage f = files[id]; return (f.cid,f.description,f.filename,f.uploader); }
}
