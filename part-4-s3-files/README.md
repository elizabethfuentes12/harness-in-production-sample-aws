# Part 4: skills on S3 Files

Part 3 with the skills read from an S3 Files mount, so the support team changes a skill without a redeploy. No VPC.

| File | What it is |
|---|---|
| `main.py` | Part 3 plus `skills_dir=os.environ["SKILLS_DIR"]` |
| `s3files.yaml` | CloudFormation: bucket, S3 Files file system, access point |
| `runtime-s3files.json` | The runtime fields that mount S3 Files |
| the rest | The same agent code as part 2; `skills/` is what you upload to the bucket |

Steps and commands: [How do I change a skill without redeploying?](../README.md#how-do-i-change-a-skill-without-redeploying).

```bash
cd part-4-s3-files
uvx cfn-lint s3files.yaml
```
