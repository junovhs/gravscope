# Homebox Webb archive integrity investigation

December 7, 2026, Pacific time. The Homebox scoring checkpoint remains **561,152 of 614,014 scorable cutouts (91.4%)**. The investigation used read-only archive access and preserved the score chunks, model checkpoint and exclusions. Scoring remains paused.

## Scoring and archive evidence

- The scorer stopped at release index **292871** after its image loader reported a broken data stream. That error alone cannot distinguish an invalid PNG from an intermittent read or a problem with the scorer’s scratch copy. [Original scoring run](https://github.com/junovhs/gravscope-runner/actions/runs/47912141737)
- The next read-only job made three complete passes over the 40,792,004,415-byte archive against the pinned 2,432-block manifest. Each pass had one 16 MiB mismatch, at a different block each time (313, 608, and 2305). The exact PNG decode step was skipped because the archive preflight failed. [Prior integrity run](https://github.com/junovhs/gravscope-runner/actions/runs/47934442262)

The fresh Homebox checks opened the archive read-only and compared every 16 MiB block and the whole-file SHA-256 against the pinned release. Device, inode, length, modification time and change time stayed stable.

| Read | Mode | Mismatched zero-based blocks | Whole-file SHA-256 |
| --- | --- | --- | --- |
| 1 | Buffered | 1556, 1870 | Different |
| 2 | Direct (`O_DIRECT`) | None | Pinned digest matched |
| 3 | Buffered | 315, 1742 | Different |
| 4 | Direct (`O_DIRECT`) | 384 | Different |
| 5 | Direct (`O_DIRECT`) | 2127 | Different |
| 6 | Buffered | None | Pinned digest matched |
| 7 | Direct (`O_DIRECT`) | None | Pinned digest matched |

[Buffered/direct comparison](https://github.com/junovhs/gravscope-runner/actions/runs/47937530057) · [Direct repeat and exact PNG check](https://github.com/junovhs/gravscope-runner/actions/runs/47938258915) · [Final buffered/direct repeat](https://github.com/junovhs/gravscope-runner/actions/runs/47938945937)

The three clean passes reproduced the pinned SHA-256 `1433fc5ce2c9c6a30a3fa728fb4f9e93aea3b44c30b0b8799741be3a6a61eb4d`. Two direct passes still failed. Changing mismatch locations and later exact passes point to an intermittent integrity fault. The failing component remains unresolved among the drive, controller, DMA, and host memory or computation paths. The final two scans followed the first rounds of space reclamation, but the investigation could not establish a causal link to capacity.

The exact PNG at index **292871** was recovered through manifest-verified direct reads. It passed the ZIP CRC check (`1fbfce2a`) and twice passed Pillow 11.3.0 verification and full RGB decode at 224 × 224. Its SHA-256 was `1dc7010643ae8cce025624bedc6f5ef8d7e9118c827142f929536c22bceddae9`. This establishes a decodable copy of the release PNG. The production threaded decoder and its scratch-file path were outside this isolated test.

## Kernel and storage checks

- The Homebox runner is a local service on the host whose kernel journal identifies it as `pop-os`. Its cache is on the root ext4 filesystem (`/dev/nvme0n1p4`). Across the five retained boots (November 4 through December 7), targeted searches found no matching disk I/O errors, NVMe timeouts or resets, ext4 corruption messages, machine-check or EDAC memory errors, or out-of-memory kills. The current boot recorded an unclean unmount of `/dev/nvme0n1p5`, the separate FAT EFI partition. The running system exposed no EDAC memory-controller counters. The NVMe controller's PCIe AER, command-error and reset counters were all zero. Privileged NVMe SMART and offline RAM diagnostics remain outstanding.
- Root space was initially 98% used, with 23.21 GB available. Cleanup removed inactive Rust build intermediates and disposable package and browser caches. It also moved generated benchmark data and three Steam installations to a separate disk with checksum verification. Steam user data and Proton prefixes stayed in place. Root free space reached **224.68 GB (72% used)**, a gain of **201.47 GB**. Journal searches around the scoring failure returned zero out-of-space records. The cause of the archive checksum mismatches remains unconfirmed.

A bounded userspace memory check used 4 GiB of anonymous RAM and ten passes over 256 blocks each. It checked 42,949,672,960 bytes against GNU SHA-256 references and observed zero mismatches. That repeated one limited RAM allocation. Full-memory and storage-path diagnostics remain open.

During the capacity cleanup, initial verification also flagged two files in a generated benchmark copy and three in a game-install copy. Two matched on independent verification. The other three were recopied from sources whose direct SHA-256 reads agreed, and the new destination checksums matched. These observations came from a separate transfer path. The failing component remains unresolved.

## Disposition

Archive integrity remains intermittent. The read-only diagnostic ran on an isolated branch from the production scorer. The existing score chunks are keyed to the production program's SHA-256. Keeping diagnostic code separate preserved their lineage and avoided triggering a scoring run. The failing component remains unresolved pending privileged NVMe diagnostics and an offline memory test.
