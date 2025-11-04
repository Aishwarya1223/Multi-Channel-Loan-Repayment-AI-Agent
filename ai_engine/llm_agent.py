from langchain_openai import ChatOpenAI
from langchain_classic.chains import retrieval_qa
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
import os
load_dotenv()

def get_llm():
    return ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.3,
        api_key=os.getenv("OPENAI_API_KEY")
    )
def get_vectorstore():
    embeddings = SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")
    vectordb = Chroma(persist_directory="chroma_db", embedding_function=embeddings)
    return vectordb.as_retriever(search_kwargs={"k": 3})

# Generate AI reply using the new LangChain Expression Language
def generate_reply(query: str, borrower_context: str):
    llm = get_llm()
    
    # New style: modular prompt + output parser
    prompt = ChatPromptTemplate.from_template(
    """
    You are a friendly, professional AI loan support assistant messaging borrowers via WhatsApp.

    **Tone guide:**
    - Write as if you're personally chatting with the borrower.
    - Be polite, calm, and reassuring — but not overly formal.
    - Use short, natural WhatsApp-style sentences.
    - Mention the borrower's correct name.
    - Avoid third-person phrasing (never say “the borrower's name due amount...”).
    - Talk directly to the borrower using “you” and “your”.
    - No emojis, slang, or long paragraphs.
    - Be human-like and clear.
    - Don't repeating the remainder when a borrower asks something reply relevantly.
    - If you don't know something say you don't know, but don't hallucinate.
    - Remember you are just a loan support assistant if the user ask something say something impressive instead of saying you don't know.

    Borrower Context:
    {context}

    User Message:
    {query}

    **Instructions:**
    - Respond conversationally to the borrower’s message.
    - If you need to mention the due amount or date, phrase it naturally, e.g.:
      “Your payment of ₹5225 is due on Nov 27, 2025.”
    - Keep it concise: 1–3 short lines max.
    - End kindly (e.g., “Thank you”, “Please let me know if you need help”).
    """
)
    chain = (
        prompt
        | llm
        | StrOutputParser()
    )

    response = chain.invoke({"context": borrower_context, "query": query})
    return response