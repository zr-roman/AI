using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Nodes;
using ModelContextProtocol;
using ModelContextProtocol.Client;

namespace RoslynReview.Tests.Infrastructure;

/// <summary>
/// The wire contract of the MCP tools: names, input schemas and output schemas, as the server advertises them.
/// <c>contract/tools.json</c> is a committed copy; the Python API generates its models from it.
/// </summary>
internal static class ContractSnapshot
{
    private static readonly JsonSerializerOptions Indented = new()
    {
        WriteIndented = true,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };

    public static string FilePath => Path.Combine(TestPaths.Contract, "tools.json");

    /// <summary>
    /// Only what a client depends on: tool descriptions and annotations are model-facing prose and are left out,
    /// so rewording a description does not count as a contract change.
    /// </summary>
    public static string Render(IEnumerable<McpClientTool> tools)
    {
        var entries = new JsonArray();
        foreach (var tool in tools.OrderBy(tool => tool.Name, StringComparer.Ordinal))
        {
            var protocol = JsonSerializer.SerializeToNode(tool.ProtocolTool, McpJsonUtilities.DefaultOptions)!.AsObject();
            var entry = new JsonObject { ["name"] = tool.Name, ["inputSchema"] = protocol["inputSchema"]?.DeepClone() };
            if (protocol["outputSchema"] is { } output)
            {
                entry["outputSchema"] = output.DeepClone();
            }

            entries.Add(entry);
        }

        // WriteIndented separates lines with Environment.NewLine, which is CRLF on Windows: the file is always LF.
        return Normalize(new JsonObject { ["tools"] = entries }.ToJsonString(Indented) + "\n");
    }

    public static string Normalize(string text) => text.ReplaceLineEndings("\n");
}
