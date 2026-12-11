# Running Selleeze on Railway

Every Selleeze customer gets their own Railway service: its own volume, its own
dashboard address and its own AI sign-in. Workspaces never share data.

## One-time: the repo

Push this code to `github.com/skilleaze/selleeze`. `railway.json` tells Railway
to build with `Dockerfile.railway`.

## For each new customer workspace

1. In the Selleeze Railway project, **New → GitHub Repo → skilleaze/selleeze**.
   Name the service after the customer (for example `selleeze-acme`).
2. **Add a volume** to the service, mounted at `/data`. Everything lives there:
   settings, `.env`, knowledge, the database and the Claude sign-in.
3. **Settings → Networking → Generate Domain** (or add a custom domain such as
   `acme.selleeze.com`). The dashboard only answers to that address.
   With a custom domain, set the variable `SELLEEZE_PUBLIC_HOST=acme.selleeze.com`
   (comma-separate several). Without it, the Railway domain is used.
4. **Variables**: `CLAUDE_CODE_OAUTH_TOKEN` = the customer's own token. The
   customer creates it on their computer with `claude setup-token` (needs their
   own Claude Pro or Max plan). Never put your own token in a customer's
   workspace.
5. Deploy. In **Deploy Logs**, copy the line
   `https://<domain>/#token=…`: that is the customer's private sign-in link.
   Send it to them privately; anyone with it can use the workspace. The token is
   stored at `/data/data/dashboard-token`; delete that file and redeploy to
   issue a new link.
6. The customer opens the link and finishes **Set up** (product, mailbox,
   address checker).

## What hosted mode changes

Locally, Selleeze only listens on `127.0.0.1`. On Railway it listens on
`0.0.0.0:$PORT`, and only when `SELLEEZE_PUBLIC_HOST` names the hostnames it may
answer to. Requests for any other hostname are refused before the token is
read, browser requests must come from `https://<that host>`, and every API call
still needs the bearer token. See `tests/test_hosted_mode.py`.

## License (AGPL-3.0)

Selleeze is a modified version of Sellbird under the GNU AGPL v3. Because
customers use it over the network, they must be able to get the source of the
exact version they run. The dashboard links to `github.com/skilleaze/selleeze`
under Set up and Help: keep that repo public and up to date with what you
deploy.
