
from fastapi import FastAPI, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from database import get_db
from models import Employee, Conversation, Message, User
from schemas import (
    EmployeeCreate,
    EmployeeResponse,
    ConversationCreate,
    ConversationResponse,
    MessageCreate,
    MessageResponse,
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
)
from ai_service import (
    detect_message_intent,
    generate_ai_response,
    generate_general_response,
    rewrite_search_query,
    contains_prompt_injection,
    run_tool_for_question
)
import os
import shutil
from fastapi import UploadFile, File
from models import Employee, Conversation, Message, Document, DocumentChunk
from pypdf import PdfReader
from docx import Document as DocxDocument
from chunking_service import split_text_into_chunks
from embedding_service import generate_embedding
from retrieval_service import retrieve_relevant_chunks
from keyword_search_service import keyword_search

from retrieval_service import retrieve_relevant_chunks
from hybrid_retrieval_service import hybrid_search
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from auth_service import hash_password, verify_password, create_access_token
from dependencies import get_current_user, get_current_admin, get_optional_user
import time
import logging


app = FastAPI(
    title="AI Enterprise Assistant",
    description="Intelligent AI-powered enterprise application",
    version="1.0.0"
)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

logger = logging.getLogger(__name__)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled error on %s %s",
        request.method,
        request.url.path
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected server error occurred."
        }
    )
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://ai-enterprise-assistant-2.onrender.com"
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "Welcome to AI Enterprise Assistant!"}

@app.get("/health")
def health_check():
    logger.info("Health check requested")
    return {"status": "Application is running"}

# User Registration API
@app.post("/api/auth/register", response_model=UserResponse)
def register_user(
    user: UserRegister,
    db: Session = Depends(get_db)
):
    email = user.email.lower().strip()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    if len(user.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 8 characters long"
        )

    new_user = User(
        name=user.name.strip(),
        email=email,
        password_hash=hash_password(user.password),
        role="user"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user
# User Login API
@app.post("/api/auth/login", response_model=TokenResponse)
def login_user(
    user: UserLogin,
    db: Session = Depends(get_db)
):
    email = user.email.lower().strip()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if not existing_user or not verify_password(
        user.password,
        existing_user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        user_id=existing_user.id,
        role=existing_user.role
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

# Verify logged-in user
@app.get("/api/auth/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user
# Employee Registration API
@app.post("/api/employees", response_model=EmployeeResponse)
def create_employee(
    employee: EmployeeCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    existing_employee = db.query(Employee).filter(
        Employee.email == employee.email
    ).first()

    if existing_employee:
        raise HTTPException(
            status_code=409,
            detail="Employee already exists"
        )

    new_employee = Employee(
        name=employee.name,
        email=employee.email,
        department=employee.department,
        role=employee.role
    )

    db.add(new_employee)
    db.commit()
    db.refresh(new_employee)

    return new_employee


# Get all employees
@app.get("/api/employees")
def get_employees(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin)
):
    return db.query(Employee).all()
# Create Conversation


@app.post(
    "/api/conversations",
    response_model=ConversationResponse
)
def create_conversation(
    conversation: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    employee = None

    if current_user and conversation.employee_id is not None:
        employee = db.query(Employee).filter(
            Employee.id == conversation.employee_id
        ).first()

    new_conversation = Conversation(
        title=conversation.title,
        employee_id=employee.id if employee else None,
        user_id=current_user.id if current_user else None,
        guest_session_id=(
            None if current_user else conversation.guest_session_id
        )
    )

    db.add(new_conversation)
    db.commit()
    db.refresh(new_conversation)

    return new_conversation


@app.delete("/api/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    employee_id: int,
    guest_session_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.employee_id == employee_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    # Protect registered-user conversations
    if conversation.user_id is not None:
        if not current_user or current_user.id != conversation.user_id:
            raise HTTPException(
                status_code=403,
                detail="Access denied to this conversation"
            )

    # Protect guest-session conversations
    elif conversation.guest_session_id is not None:
        if current_user or guest_session_id != conversation.guest_session_id:
            raise HTTPException(
                status_code=403,
                detail="Access denied to this conversation"
            )

    # Keep public/sample conversations read-only
    else:
        raise HTTPException(
            status_code=403,
            detail="Public conversations cannot be deleted"
        )

    db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).delete(synchronize_session=False)

    db.delete(conversation)
    db.commit()

    return {
        "message": "Conversation deleted successfully"
    }
    
# Send message to AI Assistant


@app.post("/api/messages")
def create_message(
    message: MessageCreate,
    guest_session_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    request_start = time.perf_counter()

    conversation = db.query(Conversation).filter(
        Conversation.id == message.conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )
        # Protect user-owned conversations
    if conversation.user_id is not None:
        if not current_user or current_user.id != conversation.user_id:
            raise HTTPException(
                status_code=403,
                detail="Access denied to this conversation"
            )
            # Protect guest-owned conversations
    elif conversation.guest_session_id is not None:
        if current_user or guest_session_id != conversation.guest_session_id:
            raise HTTPException(
                status_code=403,
                detail="Access denied to this guest conversation"
            )

    try:
        # Fetch previous conversation messages
        previous_messages = db.query(Message).filter(
            Message.conversation_id == message.conversation_id
        ).order_by(
            Message.created_at.desc()
        ).limit(6).all()

        def measure_time(label, operation):
            start = time.perf_counter()
            result = operation()

            print(
                f"{label} TIME:",
                round(time.perf_counter() - start, 2),
                "seconds"
            )

            return result

        previous_messages.reverse()

        # Automatically name the conversation
        if not previous_messages:
            title = message.content.strip()

            conversation.title = (
                title if len(title) <= 40 else title[:37] + "..."
            )

        conversation_history = "\n".join(
            f"{msg.sender}: {msg.content}"
            for msg in previous_messages
        )

        # Save user message
        user_message = Message(
            conversation_id=message.conversation_id,
            sender="user",
            content=message.content
        )

        db.add(user_message)
        db.flush()

        # Detect message intent
        intent = measure_time(
            "INTENT DETECTION",
            lambda: detect_message_intent(message.content)
        )

        print("Detected intent:", intent)

        chunks = []
        tool_result = run_tool_for_question(message.content, db=db)

        if tool_result is not None:
            if isinstance(tool_result, list):

              ai_answer = "Here is the employee breakdown by department:\n"
              for item in tool_result:
               ai_answer += (
                 f"- {item['department']}: "
                 f"{item['employee_count']} employees\n"
            )
            elif "employee_count" in message.content.lower() or "employees" in message.content.lower():
                ai_answer = f"There are {tool_result} employees in the company."
            else:
                ai_answer = f"The result is {tool_result}."
                                

        # Handle general conversation
        elif intent == "GENERAL":

            ai_answer = generate_general_response(
                user_message=message.content,
                conversation_history=conversation_history
            )

        # Handle enterprise questions using RAG
        else:

            # Rewrite search query
            search_query = measure_time(
    "QUERY REWRITING",
    lambda: rewrite_search_query(
        user_question=message.content,
        conversation_history=conversation_history
    )
)

            print("Rewritten search query:", search_query)
            print("Original user question:", message.content)

            # Identify company mentioned in question
            company_name = None

            company_query = db.query(Document).filter(
             Document.company_name.isnot(None),
             Document.status == "active"
            )
            if current_user:
                company_query = company_query.filter(
                     (Document.user_id.is_(None)) |
                     (Document.user_id == current_user.id)
                     )
            else:
                company_query = company_query.filter(
                     Document.user_id.is_(None)
                     )
            company_documents = company_query.all()

            search_text = message.content.lower()

            for document in company_documents:
                stored_name = document.company_name.lower()

                company_words = stored_name.split()

                # Match meaningful company name words
                meaningful_company_words = [
                    word for word in company_words
                    if word not in {
                        "employee", "handbook", "corporate",
                        "and", "the", "global", "corporation"
                    }
                ]

                if (
                    stored_name in search_text
                    or (
                        meaningful_company_words
                        and all(
                            word in search_text
                            for word in meaningful_company_words
                        )
                    )
                ):
                    company_name = document.company_name

                    print("Detected company:", company_name)
                    break

            retrieval_start = time.perf_counter()

            chunks = hybrid_search(
    question=search_query,
    db=db,
    top_k=3,
    company_name=company_name,
    user_id=current_user.id if current_user else None
)

            print(
                "HYBRID RETRIEVAL TIME:",
                round(time.perf_counter() - retrieval_start, 2),
                "seconds"
            )

            print("\n--- RETRIEVED CHUNKS ---")

            for chunk in chunks:
                print("Chunk ID:", chunk["chunk_id"])
                print("Document ID:", chunk["document_id"])
                print("Page Number:", chunk.get("page_number"))
                print("Hybrid Score:", chunk.get("hybrid_score"))
                print("Content:", chunk["content"])
                print("------------------------")

            # Generate AI response
                    # Screen retrieved chunks before context assembly
                    # Screen retrieved chunks before context assembly
            chunks = [
                chunk for chunk in chunks
                if not contains_prompt_injection(chunk["content"])
            ]

            print("SAFE CHUNKS RETAINED:", len(chunks))

            # Generate AI response
            if chunks:

                context = "\n\n".join(
                    chunk["content"] for chunk in chunks
                )

                ai_answer = measure_time(
                    "AI RESPONSE GENERATION",
                    lambda: generate_ai_response(
                        user_message=message.content,
                        context=context
                    )
                )

                print("AI Generated Answer:", ai_answer)

            else:
                ai_answer = (
                    "The requested information is not available "
                    "in the uploaded company documents."
                )

        # Collect source information
        sources_dict = {}

        for chunk in chunks:

            document = db.query(Document).filter(
                Document.id == chunk["document_id"]
            ).first()

            if document:

                if document.id not in sources_dict:
                    sources_dict[document.id] = {
                        "document_id": document.id,
                        "filename": document.filename,
                        "chunk_ids": [],
                        "page_numbers": [],
                        "view_url": f"/api/documents/{document.id}/view"
                    }

                sources_dict[document.id]["chunk_ids"].append(
                    chunk["chunk_id"]
                )

                page_number = chunk.get("page_number")

                if (
                    page_number is not None
                    and page_number not in
                    sources_dict[document.id]["page_numbers"]
                ):
                    sources_dict[document.id]["page_numbers"].append(
                        page_number
                    )

        sources = list(sources_dict.values())

        # Save AI response
        assistant_message = Message(
            conversation_id=message.conversation_id,
            sender="assistant",
            content=ai_answer,
            sources=sources
        )

        db.add(assistant_message)
        db.commit()

        db.refresh(user_message)
        db.refresh(assistant_message)

        print(
            "TOTAL RESPONSE TIME:",
            round(time.perf_counter() - request_start, 2),
            "seconds"
        )

        return {
            "user_message": user_message,
            "ai_response": assistant_message
        }

    except Exception as e:
        db.rollback()

        import traceback

        print("ACTUAL ERROR:", repr(e))
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Message processing failed"
        )


# Get messages for a conversation
@app.get("/api/conversations/{conversation_id}/messages")
def get_messages(
    conversation_id: int,
    guest_session_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    # Protect registered-user conversations
    if conversation.user_id is not None:
        if not current_user or current_user.id != conversation.user_id:
            raise HTTPException(
                status_code=403,
                detail="Access denied to this conversation"
            )

    # Protect guest-session conversations
    elif conversation.guest_session_id is not None:
        if current_user or guest_session_id != conversation.guest_session_id:
            raise HTTPException(
                status_code=403,
                detail="Access denied to this conversation"
            )

    return db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at).all()

# Document Upload API
UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.post("/api/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    allowed_extensions = [".pdf", ".docx", ".txt"]

    extension = os.path.splitext(file.filename)[1].lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and TXT files are allowed"
        )

    existing_document = db.query(Document).filter(
        Document.filename == file.filename,
        Document.status == "active"
    ).first()

    if existing_document:
        raise HTTPException(
            status_code=409,
            detail="A document with this filename already exists"
        )

    file_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    new_document = Document(
        filename=file.filename,
        file_path=file_path,
        user_id=current_user.id if current_user else None
    )

    db.add(new_document)
    db.commit()
    db.refresh(new_document)

    extract_document_text(new_document.id, db)
    process_document(new_document.id, db)
    generate_document_embeddings(new_document.id, db)

    return {
        "message": "Document uploaded successfully",
        "document_id": new_document.id,
        "filename": new_document.filename
    }
@app.get("/api/documents/archived")
def get_archived_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    query = db.query(Document).filter(
        Document.status == "archived"
    )

    if current_user:
        query = query.filter(
            (Document.user_id == None) |
            (Document.user_id == current_user.id)
        )
    else:
        query = query.filter(
            Document.user_id == None
        )

    documents = query.order_by(
        Document.id.desc()
    ).all()

    return [
        {
            "id": document.id,
            "filename": document.filename
        }
        for document in documents
    ]

@app.patch("/api/documents/{document_id}/restore")
def restore_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    document.status = "active"
    db.commit()
    db.refresh(document)

    return {
        "message": "Document restored successfully",
        "document_id": document.id,
        "status": document.status
    }
@app.delete("/api/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = None

    if document.file_path:
        upload_dir = os.path.normcase(
            os.path.realpath(UPLOAD_DIR)
        )

        file_path = os.path.normcase(
            os.path.realpath(document.file_path)
        )

        try:
            if os.path.commonpath(
                [upload_dir, file_path]
            ) != upload_dir:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid document file path"
                )
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid document file path"
            )

    try:
        # Delete associated document chunks
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete(synchronize_session=False)

        # Delete document record
        db.delete(document)

        db.commit()

    except Exception as e:
        db.rollback()
        print("DOCUMENT DELETE ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to delete document"
        )

    # Delete original uploaded file
    file_status = "not_found"

    if file_path and os.path.isfile(file_path):
        try:
            os.remove(file_path)
            file_status = "deleted"
        except OSError as e:
            print("FILE DELETE ERROR:", repr(e))
            file_status = "failed"

    return {
        "message": "Document deletion completed",
        "document_id": document_id,
        "file_status": file_status
    }
@app.patch("/api/documents/{document_id}/archive")
def archive_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    document.status = "archived"
    db.commit()
    db.refresh(document)

    return {
        "message": "Document archived successfully",
        "document_id": document.id,
        "status": document.status
    }
# Get all conversations for an employee
@app.get("/api/conversations")
def get_conversations(
    employee_id: int,
    guest_session_id: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    query = db.query(Conversation).filter(
        Conversation.employee_id == employee_id
    )

    if current_user:
        query = query.filter(
            (Conversation.user_id == current_user.id) |
            (
                (Conversation.user_id == None) &
                (Conversation.guest_session_id == None)
            )
        )
    else:
        query = query.filter(
            Conversation.user_id == None
        )

        if guest_session_id:
            query = query.filter(
                (Conversation.guest_session_id == guest_session_id) |
                (Conversation.guest_session_id == None)
            )
        else:
            query = query.filter(
                Conversation.guest_session_id == None
            )

    conversations = query.order_by(
        Conversation.created_at.desc()
    ).all()

    return [
        {
            "id": conversation.id,
            "title": conversation.title,
            "employee_id": conversation.employee_id,
            "created_at": conversation.created_at
        }
        for conversation in conversations
    ]

# Extract text from uploaded documents
def extract_document_text(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    extension = os.path.splitext(document.filename)[1].lower()

    try:
        extracted_pages = []

        if extension == ".pdf":
            reader = PdfReader(document.file_path)
            document.page_count = len(reader.pages)
           
            for page_number, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                if "work" in page_text.lower():
                 print(f"\n--- PAGE {page_number} ---")
                 print(page_text)

                extracted_pages.append(
                    f"[PAGE {page_number}]\n{page_text}"
                )

            extracted_text = "\n\n".join(extracted_pages)

        elif extension == ".docx":
            doc = DocxDocument(document.file_path)
            extracted_text = "\n".join(
                paragraph.text for paragraph in doc.paragraphs
            )

        elif extension == ".txt":
            with open(document.file_path, "r", encoding="utf-8") as file:
                extracted_text = file.read()

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported document format"
            )

        document.extracted_text = extracted_text

        company_name = None

        for line in extracted_text.splitlines():
            line = line.strip()

            if not line or line.startswith("[PAGE"):
                continue
            if line.lower().startswith("page ") and line[5:].strip().isdigit():
                continue
            company_name = line.split("|")[0].strip()
            break

        document.company_name = company_name

        print("DEBUG extracted company:", company_name)
        print("DEBUG before commit:", document.company_name)

        db.commit()
        db.refresh(document)

        print("DEBUG after commit:", document.company_name)

        return {
            "message": "Text extracted successfully",
            "document_id": document.id,
            "filename": document.filename,
            "page_count": document.page_count,
            "extracted_text": extracted_text
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Document text extraction failed"
        )

    
# Create and store document chunks

@app.post("/api/documents/{document_id}/process")
def process_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if not document.extracted_text:
        raise HTTPException(
            status_code=400,
            detail="Extract document text first"
        )

    try:
        # Generate chunks with page numbers
        chunks = split_text_into_chunks(document.extracted_text)

        # Validate page numbers
        for chunk in chunks:
            page_number = chunk["page_number"]

            if (
    document.page_count > 0
    and (
        page_number is None
        or not (1 <= page_number <= document.page_count)
    )
):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid page number: {page_number}"
                )

        # Remove old chunks and their embeddings
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete(synchronize_session=False)

        # Insert newly generated chunks
        for chunk in chunks:
            db.add(
                DocumentChunk(
                    document_id=document_id,
                    chunk_text=chunk["content"],
                    page_number=chunk["page_number"],
                    embedding=None
                )
            )

        db.commit()

        return {
            "message": "Document reprocessed successfully",
            "document_id": document_id,
            "total_chunks": len(chunks)
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Document processing failed"
        )
@app.get("/api/documents")
def get_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    query = db.query(Document).filter(
        Document.status == "active"
    )

    if current_user:
        query = query.filter(
            (Document.user_id == None) |
            (Document.user_id == current_user.id)
        )
    else:
        query = query.filter(
            Document.user_id == None
        )

    documents = query.order_by(
        Document.id.desc()
    ).all()

    return [
        {
            "id": document.id,
            "filename": document.filename
        }
        for document in documents
    ]
@app.get("/api/documents/{document_id}/view")
def view_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if document.user_id is not None:
        if not current_user or document.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Access denied to this document"
            )

    if not os.path.isfile(document.file_path):
        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )

    return FileResponse(
        path=document.file_path,
        media_type="application/pdf",
        filename=document.filename,
        content_disposition_type="inline"
    )

@app.post("/api/documents/{document_id}/generate-embeddings")
def generate_document_embeddings(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin)
):
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).all()

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="No chunks found for this document"
        )

    try:
        for chunk in chunks:
            chunk.embedding = generate_embedding(chunk.chunk_text)

        db.commit()

        return {
            "message": "Embeddings generated successfully",
            "document_id": document_id,
            "total_embeddings": len(chunks)
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Embedding generation failed"
        )

def verify_document_access(
    document_id: int,
    db: Session,
    current_user: User = None
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if document.user_id is not None:
        if not current_user or document.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Access denied to this document"
            )

    return document

@app.get("/api/documents/{document_id}/search")
def search_document(
    document_id: int,
    question: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    verify_document_access(document_id, db, current_user)

    results = retrieve_relevant_chunks(
        question=question,
        db=db,
        top_k=3,
        document_id=document_id
    )

    return {
        "question": question,
        "results": results
    }

@app.get("/api/documents/{document_id}/keyword-search")
def search_document_by_keyword(
    document_id: int,
    question: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    verify_document_access(document_id, db, current_user)

    results = keyword_search(
        question=question,
        db=db,
        top_k=3,
        document_id=document_id
    )

    return {
        "question": question,
        "total_results": len(results),
        "results": results
    }
@app.get("/api/documents/{document_id}/hybrid-search")
def search_document_hybrid(
    document_id: int,
    question: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user)
):
    verify_document_access(document_id, db, current_user)

    results = hybrid_search(
        question=question,
        db=db,
        top_k=3,
        document_id=document_id
    )

    return {
        "question": question,
        "total_results": len(results),
        "results": results
    }



