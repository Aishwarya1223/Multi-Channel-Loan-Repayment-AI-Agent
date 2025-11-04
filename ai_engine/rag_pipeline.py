import os
from dotenv import load_dotenv
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from borrowers.models import BorrowerConversation

load_dotenv()

CHROMA_DB_DIR = "chroma_db"

def get_embeddings():
    return SentenceTransformerEmbeddings(model_name="all-MiniLM-L6-v2")

def build_borrower_documents():
    borrowers = BorrowerConversation.objects.all()
    docs = []

    for b in borrowers:
        borrower_text = (
            f"Borrower Name: {b.name}\n"
            f"Phone: {b.phone}\n"
            f"Loan Amount: ₹{b.loan_amount}\n"
            f"Due Date: {b.due_date}\n"
            f"Last Payment: {b.last_payment_date}\n"
            f"Status: {b.status}\n"
        )
        docs.append(borrower_text)
    return docs

def create_vectorstore():
    print("Creating borrower embeddings for RAG...")
    embeddings = get_embeddings()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    documents = build_borrower_documents()

    # Split borrower info into chunks
    split_docs = []
    for doc in documents:
        split_docs.extend(text_splitter.split_text(doc))

    # Create & persist Chroma vector DB
    vectordb = Chroma.from_texts(split_docs, embedding=embeddings, persist_directory=CHROMA_DB_DIR)
    vectordb.persist()
    print("Borrower embeddings stored successfully!")
    return vectordb


def load_vectorstore():
    embeddings = get_embeddings()
    vectordb = Chroma(persist_directory=CHROMA_DB_DIR, embedding_function=embeddings)
    return vectordb.as_retriever(search_kwargs={"k": 3})

def retrieve_context(query: str):
    retriever = load_vectorstore()
    results = retriever.get_relevant_documents(query)

    context = "\n\n".join([r.page_content for r in results])
    return context
