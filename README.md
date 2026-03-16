# SkillSync

**SkillSync** is a lightning-fast, AI-powered talent search engine designed to instantly identify top global academic researchers and experts in highly specific niches. 

Instead of hoarding and querying massive pre-indexed databases, SkillSync utilizes a **Just-In-Time (JIT) architecture** coupled with an **LLM Critique Filter** to locate active researchers, evaluate their exact relevance to your query, and deliver rich profiles directly to your screen in milliseconds.

![SkillSync Search UI](https://github.com/Sreekuttanls/skillsync-clone/assets/87220567/sample-ui-image) *Replace with a real screenshot of your UI*

## Features

- 🔍 **Real-Time Semantic Proxying**: Searches across OpenAlex's 250+ million academic papers instantly based on natural language queries.
- 🧠 **AI Keyword Extraction**: Automatically distilled complex user queries into precise academic search terms using GPT-3.5-Turbo.
- 🎯 **LLM Critique Engine**: OpenAI acts as an elite technical recruiter, evaluating raw author profiles against your *original query*, generating dynamic Math Scores (0-100%), and drafting bespoke 2-sentence justifications explaining *why* they fit.
- 🚫 **Survey Filter Rules**: The AI actively penalizes authors whose primary highly-cited works are just "Reviews" or "Surveys", ensuring you only see the actual innovators and system builders.
- 🏢 **Rich Author Context**: Instantly aggregates and displays the researcher's primary institution, OpenAlex ID, and top 3 most relevant papers alongside their AI Critique block.

## Architecture

This project is structured as a monorepo consisting of two parts:

### 1. The Frontend (`/web`)
A highly-responsive, modern React interface built with **Next.js 15**, **React**, and **Tailwind CSS**. It provides a sleek, dark-mode focused UI that surfaces real-time search results, AI critique components, and provides direct links to live academic profiles.

### 2. The Python Backend Data Pipeline (`root`)
The initial foundation of the project includes robust Python data extraction pipelines built with `aiohttp` and Google BigQuery. While the search evolved into a JIT proxy model, the codebase retains the ability to rapidly scrape asynchronous batches of global data from OpenAlex and GHArchive into CSV targets.

## Setup & Local Development

### Prerequisites
- Node.js (v18+)
- Bun or npm
- Python 3.9+
- OpenAI API Key

### Getting Started

1. **Clone the repository**
   ```bash
   git clone https://github.com/Sreekuttanls/skillsync-clone.git
   cd skillsync-clone
   ```

2. **Configure your environment**
   Create a `.env.local` file inside the `web/` directory and add your OpenAI API Key:
   ```bash
   OPENAI_API_KEY="your-openai-api-key-here"
   ```

3. **Install Next.js Dependencies**
   ```bash
   cd web
   bun install # or npm install
   ```

4. **Run the Development Server**
   ```bash
   bun run dev # or npm run dev
   ```

5. Open [http://localhost:3000](http://localhost:3000) in your browser to see the application live.

## Technologies Used

- **Frontend**: Next.js, React, Tailwind CSS, Lucide Icons
- **AI / LLMs**: OpenAI (gpt-3.5-turbo)
- **APIs**: OpenAlex API
- **Data Pipeline**: Python, asyncio, Google BigQuery, Supabase (pgvector)
