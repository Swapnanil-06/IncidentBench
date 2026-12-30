# Publishing branches

The local repository was started from an empty remote. Each feature branch is preserved and merged locally with a merge commit. GitHub access was unavailable during the initial build.

To reproduce the feature PR sequence remotely from an empty repository (when connected), publish the root commit as main first, then push feature branches and open/merge each PR in this order:

1. feat/production-environment
2. feat/incidents-evaluation
3. feat/agent-runtime
4. feat/retro-dashboard
5. feat/docs-ci
6. feat/provider-validation

Do not push the final merged main first if maintaining a real sequence of pull requests is important. Remote merge commits may have different IDs from local merges. Review diffs and confirm the remote is still empty before bootstrapping it.
