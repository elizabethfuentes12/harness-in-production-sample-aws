"""The files the README passes to the AgentCore CLI and to CloudFormation.

The regular expressions and rules come from the AgentCore CLI 1.6.0 project schema
(@aws/agentcore-cdk, schema/schemas/agent-env.js), so a typo fails here before a deploy.
"""

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

S3FILES_ACCESS_POINT_ARN = re.compile(
    r"^arn:aws[-a-z]*:s3files:[a-z][a-z0-9-]*:[0-9]{12}:file-system/fs-[0-9a-f]{17,40}/access-point/fsap-[0-9a-f]{17,40}$"
)
MOUNT_PATH = re.compile(r"^/mnt/[a-zA-Z0-9._-]+/?$")
ENV_VAR_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def test_harness_tool_is_one_remote_mcp_server():
    tools = json.loads((ROOT / "part-1-harness" / "tools.json").read_text())
    assert tools == [
        {
            "type": "remote_mcp",
            "name": "exa",
            "config": {"remoteMcp": {"url": "https://mcp.exa.ai/mcp"}},
        }
    ]


def test_harness_has_its_own_product_assistant_instructions():
    prompt = (ROOT / "part-1-harness" / "system-prompt.md").read_text()
    assert prompt.startswith(
        "You are a product assistant for an online electronics store."
    )
    assert "part-1-harness/system-prompt.md" in (ROOT / "README.md").read_text()


def test_runtime_s3files_fields_match_the_cli_schema():
    fields = json.loads((ROOT / "part-4-s3-files" / "runtime-s3files.json").read_text())

    # The CLI accepts an S3 Files access point only in VPC mode or in PUBLIC mode on V2.
    assert fields["platformVersion"] == "V2"
    assert fields["networkMode"] == "PUBLIC"

    (mount,) = fields["filesystemConfigurations"]
    access_point = mount["s3FilesAccessPoint"]
    assert MOUNT_PATH.match(access_point["mountPath"])
    example_arn = "arn:aws:s3files:us-east-1:111111111111:file-system/fs-0123456789abcdef0/access-point/fsap-0123456789abcdef0"
    assert S3FILES_ACCESS_POINT_ARN.match(example_arn)
    assert access_point["accessPointArn"].startswith(
        "<"
    )  # placeholder, filled from the stack output

    (env,) = fields["envVars"]
    assert ENV_VAR_NAME.match(env["name"]) and env["name"] == "SKILLS_DIR"
    assert env["value"] == access_point["mountPath"].rstrip("/") + "/skills"


class CloudFormationLoader(yaml.SafeLoader):
    """SafeLoader that keeps CloudFormation short-form tags (!Ref, !Sub, !GetAtt) as plain values."""


def _cfn_tag(loader, tag_suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return {tag_suffix: loader.construct_scalar(node)}
    if isinstance(node, yaml.SequenceNode):
        return {tag_suffix: loader.construct_sequence(node)}
    return {tag_suffix: loader.construct_mapping(node)}


CloudFormationLoader.add_multi_constructor("!", _cfn_tag)


def _template():
    # CloudFormationLoader subclasses SafeLoader: it only adds tag handlers that return plain dicts.
    return yaml.load(
        (ROOT / "part-4-s3-files" / "s3files.yaml").read_text(),
        Loader=CloudFormationLoader,
    )


def test_s3files_stack_creates_the_expected_resources():
    resources = _template()["Resources"]
    assert {name: r["Type"] for name, r in resources.items()} == {
        "Bucket": "AWS::S3::Bucket",
        "BucketPolicy": "AWS::S3::BucketPolicy",
        "S3FilesRole": "AWS::IAM::Role",
        "FileSystem": "AWS::S3Files::FileSystem",
        "AccessPoint": "AWS::S3Files::AccessPoint",
    }
    assert set(_template()["Outputs"]) == {"BucketName", "Prefix", "AccessPointArn"}


def test_bucket_is_private_encrypted_versioned_and_tls_only():
    resources = _template()["Resources"]
    bucket = resources["Bucket"]["Properties"]
    assert bucket["VersioningConfiguration"] == {
        "Status": "Enabled"
    }  # required by S3 Files
    assert all(bucket["PublicAccessBlockConfiguration"].values())
    assert len(bucket["PublicAccessBlockConfiguration"]) == 4
    assert bucket["BucketEncryption"]["ServerSideEncryptionConfiguration"][0][
        "ServerSideEncryptionByDefault"
    ]
    (statement,) = resources["BucketPolicy"]["Properties"]["PolicyDocument"][
        "Statement"
    ]
    assert statement["Effect"] == "Deny"
    assert statement["Condition"] == {"Bool": {"aws:SecureTransport": "false"}}


def test_only_s3files_can_assume_the_sync_role_from_this_account():
    role = _template()["Resources"]["S3FilesRole"]["Properties"]
    (trust,) = role["AssumeRolePolicyDocument"]["Statement"]
    assert trust["Principal"] == {"Service": "elasticfilesystem.amazonaws.com"}
    assert trust["Condition"]["StringEquals"] == {
        "aws:SourceAccount": {"Ref": "AWS::AccountId"}
    }
    for policy in role["Policies"]:
        for statement in policy["PolicyDocument"]["Statement"]:
            assert statement["Effect"] == "Allow"
            assert statement["Resource"] != "*"


def test_readme_uploads_skills_under_the_file_system_prefix():
    prefix = _template()["Parameters"]["Prefix"]["Default"]
    readme = (ROOT / "README.md").read_text()
    assert f"s3://$BUCKET/{prefix}skills/" in readme


def test_readme_copies_every_file_the_agent_needs():
    readme = (ROOT / "README.md").read_text()
    not_copied = {"uv.lock", "README.md", "s3files.yaml", "runtime-s3files.json"}
    for part in PARTS:
        (files,) = re.findall(
            rf"cp -R \.\./{part}/\{{([^}}]+)\}} app/CustomerAgent/", readme
        )
        needed = {
            p.name
            for p in (ROOT / part).iterdir()
            if not p.name.startswith((".", "__")) and p.name not in not_copied
        }
        assert set(files.split(",")) == needed, part


def test_every_part_has_the_same_agent_code_except_main():
    """Parts 2 to 4 each run on their own, so they carry a copy of the agent. The copies must not drift."""
    for name in [
        "agent.py",
        "customer_service_tools.py",
        "system-prompt.md",
        "pyproject.toml",
    ]:
        texts = {(ROOT / part / name).read_text() for part in PARTS}
        assert len(texts) == 1, name
    skills = {
        tuple(
            (p.relative_to(ROOT / part).as_posix(), p.read_text())
            for p in sorted((ROOT / part / "skills").rglob("*.md"))
        )
        for part in PARTS
    }
    assert len(skills) == 1


PARTS = ["part-2-runtime", "part-3-memory", "part-4-s3-files"]


def test_readme_installs_each_step_entrypoint_in_order():
    readme = (ROOT / "README.md").read_text()
    steps = re.findall(r"cp -R \.\./(part-[\w-]+)/\{[^}]+\} app/CustomerAgent/", readme)
    assert steps == PARTS


def test_walkthrough_notebook_matches_the_readme():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "build_notebook", ROOT / "scripts" / "build_notebook.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    current = json.loads((ROOT / "docs" / "walkthrough.ipynb").read_text())
    assert current == module.build(), (
        "README changed: run python scripts/build_notebook.py"
    )


def test_readme_images_exist():
    readme = (ROOT / "README.md").read_text()
    images = re.findall(r"!\[[^\]]*\]\((docs/images/[\w-]+\.png)\)", readme)
    assert len(images) == 6
    for image in images:
        assert (ROOT / image).exists()
        assert (ROOT / image).with_suffix(".svg").exists()
