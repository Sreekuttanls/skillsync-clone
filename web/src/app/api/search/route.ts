import { NextResponse } from "next/server";
import OpenAI from "openai";

const openaiKey = process.env.OPENAI_API_KEY!;
const openai = new OpenAI({ apiKey: openaiKey });

export async function POST(req: Request) {
  try {
    const { query } = await req.json();

    if (!query) {
      return NextResponse.json({ error: "Query is required" }, { status: 400 });
    }

    // 1. Extract core academic keywords using a fast AI prompt
    const completion = await openai.chat.completions.create({
      model: "gpt-3.5-turbo",
      messages: [
        {
          role: "system",
          content: "You are a specialized parsing assistant. Extract the core academic research topics or technical keywords from the user's natural language query. Return ONLY a concise, comma-separated list of 1-3 keywords or short phrases. Do not include introductory text."
        },
        { role: "user", content: query }
      ],
      temperature: 0.1,
      max_tokens: 20
    });

    const extractedTopics = completion.choices[0]?.message?.content?.trim() || query;
    console.log(`[API] Original Query: "${query}" -> Extracted Topics: "${extractedTopics}"`);

    // 2. Query OpenAlex for works matching the extracted technical keywords
    // We let OpenAlex sort by default relevance, while requiring at least 10 citations and explicitly excluding 'review' types
    const openAlexUrl = `https://api.openalex.org/works?search=${encodeURIComponent(extractedTopics)}&filter=cited_by_count:>10,type:!review&per-page=30&mailto=skillsync-clone@example.com`;
    
    const response = await fetch(openAlexUrl);
    if (!response.ok) {
      throw new Error(`OpenAlex API error: ${response.status}`);
    }
    
    const data = await response.json();
    const works = data.results || [];
    
    // 2. Extract unique top authors from those works
    const authorsMap = new Map<string, any>();
    
    for (const work of works) {
      const authorships = work.authorships || [];
      for (const auth of authorships) {
        const authorId = auth.author?.id;
        if (authorId) {
          if (!authorsMap.has(authorId)) {
            if (authorsMap.size >= 40) continue; // Track up to 40 unique authors for the AI to filter down
            
            authorsMap.set(authorId, {
              openalex_id: authorId.split("/").pop(), // e.g. "A5084553837"
              name: auth.author?.display_name,
              institutions: auth.institutions?.map((i: any) => i.display_name).join(", "),
              papers: []
            });
          }
          
          // Add up to 5 papers per author to give the AI enough context
          const authorData = authorsMap.get(authorId);
          if (authorData.papers.length < 5) {
            // Avoid duplicate papers
            if (!authorData.papers.find((p: any) => p.title === work.title)) {
              authorData.papers.push({
                title: work.title,
                citations: work.cited_by_count,
              });
            }
          }
        }
      }
    }
    
    // Convert to array and filter out any authors without papers just in case
    const results = Array.from(authorsMap.values());
    console.log(`[API] Found ${results.length} candidate researchers. Running AI critique...`);
    
    // 3. AI Critique and Filtering
    const aiPrompt = `
You are an expert technical recruiter and academic evaluator.
A user is searching for researchers with the following query: "${query}"

CRITICAL RECRUITING RULE:
The user explicitly wants INnovators who build actual systems. You MUST heavily penalize researchers whose main highly-cited works are just "Reviews", "Surveys", "Overviews", or "Comparative Analyses" rather than novel architectures, algorithms, or implementations. 
If their top papers are just summarizing other peoples' work, give them a very low score (< 0.2) and explicitly state in the summary why they were penalized.

Here is a list of top researchers extracted from an academic database:
${JSON.stringify(results, null, 2)}

Please evaluate EVERY researcher's relevance to the specific user query based on their papers and citations. 
Return a JSON object containing a "researchers" array.
DO NOT filter anyone out. Return the top 20 researchers from the list. Provide a strict Match Score percentage for each one.
For each researcher, provide:
- "scholar_id": Their original openalex_id
- "ai_profile_summary": A dense 2 sentence critique explaining how relevant they are to the user's specific query. Mention if they were penalized for being a review/survey author.
- "similarity": A strict relevance score between 0.0 and 1.0. Use high scores (>0.8) for innovators of actual systems. Use low scores (<0.3) for authors of surveys, or tangentially related researchers.
- "relevant_works": An array of 1 to 3 of their most relevant papers from the provided context list. Format: [{"title": "...", "citations": 123}]

Only return valid JSON: {"researchers": [{"scholar_id": "...", "ai_profile_summary": "...", "similarity": 0.95, "relevant_works": []}]}
`;

    const critiqueCompletion = await openai.chat.completions.create({
      model: "gpt-3.5-turbo",
      response_format: { type: "json_object" },
      messages: [{ role: "system", content: aiPrompt }],
      temperature: 0.1,
      // No max_tokens set here, allowing it to return the full 20
    });

    const critiqueContent = critiqueCompletion.choices[0]?.message?.content || '{"researchers": []}';
    let scoredResearchers = [];
    try {
      const parsed = JSON.parse(critiqueContent);
      scoredResearchers = parsed.researchers || [];
    } catch (e) {
      console.error("Failed to parse AI critique", e);
    }
    
    // 4. Merge the AI critique with the original author metadata
    const finalResults = scoredResearchers.map((aiData: any) => {
      const originalInfo = results.find(r => r.openalex_id === aiData.scholar_id);
      if (!originalInfo) return null;
      return {
        name: originalInfo.name,
        scholar_id: originalInfo.openalex_id,
        ai_profile_summary: aiData.ai_profile_summary,
        similarity: aiData.similarity,
        relevant_works: aiData.relevant_works || []
      };
    }).filter(Boolean);
    
    // Sort by similarity descending
    finalResults.sort((a: any, b: any) => b.similarity - a.similarity);

    return NextResponse.json({ results: finalResults });
  } catch (error: any) {
    console.error("API error:", error);
    return NextResponse.json(
      { error: error.message || "Internal server error" },
      { status: 500 }
    );
  }
}
