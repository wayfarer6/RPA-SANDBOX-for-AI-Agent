# Use VS Code Copilot to run a Java sample in RPA Sandbox

This guide applies to a build that includes the MCP file-exchange and guest Java changes. The public VSIX 0.5.44 does not include these tools.

## Prepare the workspace

1. Create an empty test folder and use **File → Open Folder…** in desktop VS Code. Verify you trust the folder. The local MCP provider does not publish a server in an empty VS Code window.
2. In **RPA Sandbox → Setup & Diagnostics**, prepare the Python environment. See the [VS Code Quick Start](quick-start-vsix.en.md).
3. For file exchange, start a managed sandbox and use the existing VSIX local stdio connection. To run Java with per-agent credentials, use a private managed-sandbox profile with both file exchange and guest development enabled. Install a JDK **inside the guest**; the default image does not include one.
4. Use loopback HTTP if the MCP client runs on the same host, or private HTTPS for a different host. See [the server guide](../vps/README.md#optional-mcp-file-exchange). Store the HTTP bearer and the sandbox UUID/token in the client's protected storage, not in chat or a shared config file.
5. Check **MCP: List Servers**, then check **Chat: Open Customizations → MCP Servers** in the actual Copilot session. Editor discovery does not prove that the session can call a tool.

## Send, run, and retrieve

Use a new test sandbox. The sample writes `result.txt` in the guest exchange folder without overwriting an existing file.

```java
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;

class Hello {
    public static void main(String[] args) throws Exception {
        String output = "Hello from RPA Sandbox" + System.lineSeparator();
        Path exchange = Path.of(System.getProperty("user.home"), "RPA Exchange");
        Files.writeString(exchange.resolve("result.txt"), output, StandardOpenOption.CREATE_NEW);
        System.out.print(output);
    }
}
```

> Work only in my test sandbox. Upload the sample above as Hello.java using RPA Sandbox's files tool. Run it with the guest Java tool, then download result.txt and confirm it contains Hello from RPA Sandbox. If the sandbox or the tools are unavailable, stop and report why. Do not use the host terminal as a fallback.

Verify the upload, the guest process exit code, and the downloaded file contents. **Take Over** blocks new guest runs while the user has control; it does not prove that a process already running was stopped.
