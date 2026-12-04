from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database import Base



# Employee table
class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    department = Column(String(100))
    role = Column(String(50))

    conversations = relationship("Conversation", back_populates="employee")


# Conversation table
class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200))
    employee_id = Column(Integer, ForeignKey("employees.id"))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    guest_session_id = Column(String(100), nullable=True, index=True)
    user = relationship("User", back_populates="conversations")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    employee = relationship("Employee", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation")


# Message table
# Message table
class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"))
    sender = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)

    sources = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    conversation = relationship("Conversation", back_populates="messages")

# Document table


# Document table
class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    company_name = Column(String(200), nullable=True)
    file_path = Column(String(500))
    uploaded_by = Column(Integer, ForeignKey("employees.id"))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    extracted_text = Column(Text)
    page_count = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0"
    )

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    status = Column(
        String(20),
        nullable=False,
        default="active",
        server_default="active"
    )


# Document Chunk table
class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        Integer,
        ForeignKey("documents.id"),
        nullable=False
    )

    chunk_text = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    embedding = Column(JSON, nullable=True)
# User Authentication table
class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)

    role = Column(
        String(20),
        nullable=False,
        default="user",
        server_default="user"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    conversations = relationship("Conversation", back_populates="user")