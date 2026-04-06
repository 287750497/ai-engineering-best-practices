"""
RAG系统完整实现 - 解决"陷阱1：把'能生成'误认为'系统可用'"

这个示例展示了如何构建一个生产级的RAG系统，包括：
1. 文档加载和预处理
2. 向量存储和检索
3. 检索结果重排序
4. 回答生成和格式约束
5. Fallback机制

作者: AI工程化实践
公众号: ai-engineering
"""

import os
from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum

# LangChain相关导入
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.schema import Document

# 配置
class Config:
    """系统配置"""
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    VECTOR_STORE_PATH = "./vector_db"
    CHUNK_SIZE = 500
    CHUNK_OVERLAP = 50
    TOP_K = 5
    TEMPERATURE = 0.3
    MAX_RETRIES = 3


class ResponseStatus(Enum):
    """回答状态"""
    SUCCESS = "success"
    NO_RELEVANT_DOCS = "no_relevant_docs"
    LLM_ERROR = "llm_error"
    FALLBACK_TRIGGERED = "fallback_triggered"


@dataclass
class RAGResponse:
    """RAG系统响应"""
    answer: str
    status: ResponseStatus
    sources: List[Dict]
    confidence: float
    fallback_used: bool = False


class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=Config.CHUNK_SIZE,
            chunk_overlap=Config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", "。", "；", " ", ""]
        )
    
    def load_documents(self, file_paths: List[str]) -> List[Document]:
        """加载文档"""
        documents = []
        for path in file_paths:
            if path.endswith('.pdf'):
                loader = PyPDFLoader(path)
            else:
                loader = TextLoader(path, encoding='utf-8')
            documents.extend(loader.load())
        return documents
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """分割文档"""
        return self.text_splitter.split_documents(documents)


class VectorStoreManager:
    """向量存储管理器"""
    
    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=Config.OPENAI_API_KEY
        )
        self.vector_store = None
    
    def create_vector_store(self, documents: List[Document]) -> Chroma:
        """创建向量存储"""
        self.vector_store = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory=Config.VECTOR_STORE_PATH
        )
        self.vector_store.persist()
        return self.vector_store
    
    def load_vector_store(self) -> Chroma:
        """加载向量存储"""
        self.vector_store = Chroma(
            persist_directory=Config.VECTOR_STORE_PATH,
            embedding_function=self.embeddings
        )
        return self.vector_store
    
    def similarity_search(self, query: str, k: int = Config.TOP_K) -> List[Document]:
        """相似度搜索"""
        if not self.vector_store:
            raise ValueError("Vector store not initialized")
        return self.vector_store.similarity_search(query, k=k)


class Reranker:
    """检索结果重排序器"""
    
    def rerank(self, query: str, documents: List[Document]) -> List[Document]:
        """
        简单的重排序策略：
        1. 检查查询关键词在文档中的出现频率
        2. 考虑文档长度（避免过长或过短）
        3. 返回排序后的文档
        """
        scored_docs = []
        query_keywords = set(query.lower().split())
        
        for doc in documents:
            content = doc.page_content.lower()
            # 关键词匹配分数
            keyword_score = sum(1 for kw in query_keywords if kw in content)
            # 长度分数（适中长度得分高）
            length_score = 1.0 if 200 < len(content) < 800 else 0.5
            # 综合分数
            total_score = keyword_score * length_score
            scored_docs.append((doc, total_score))
        
        # 按分数排序
        scored_docs.sort(key=lambda x: x[1], reverse=True)
        return [doc for doc, _ in scored_docs]


class FallbackHandler:
    """Fallback处理器"""
    
    def __init__(self):
        self.fallback_templates = {
            "no_relevant_docs": "根据现有资料，我无法找到与您问题直接相关的信息。建议您：\n1. 换个方式描述您的问题\n2. 联系人工客服：xxx\n3. 查看常见问题文档：[链接]",
            "low_confidence": "我找到了一些相关信息，但置信度较低。以下是参考内容：\n\n{partial_answer}\n\n建议您核实关键信息。",
            "llm_error": "系统暂时无法处理您的请求，请稍后重试或联系技术支持。"
        }
    
    def get_fallback_response(self, reason: str, partial_answer: str = "") -> str:
        """获取Fallback回复"""
        template = self.fallback_templates.get(reason, self.fallback_templates["llm_error"])
        return template.format(partial_answer=partial_answer)


class RAGSystem:
    """
    生产级RAG系统
    
    特性：
    - 文档智能分割
    - 向量检索 + 重排序
    - 回答置信度评估
    - 多层级Fallback机制
    """
    
    def __init__(self):
        self.doc_processor = DocumentProcessor()
        self.vector_manager = VectorStoreManager()
        self.reranker = Reranker()
        self.fallback_handler = FallbackHandler()
        
        # 初始化LLM
        self.llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=Config.TEMPERATURE,
            openai_api_key=Config.OPENAI_API_KEY
        )
        
        # 自定义Prompt模板
        self.qa_prompt = PromptTemplate(
            template="""基于以下参考资料回答问题。如果资料不足以回答问题，请明确说明。

参考资料：
{context}

问题：{question}

要求：
1. 回答必须基于提供的参考资料
2. 如果资料不足，回答"根据现有资料，无法确定"
3. 保持回答简洁，控制在200字以内
4. 在回答末尾标注信息来源

回答：""",
            input_variables=["context", "question"]
        )
    
    def ingest_documents(self, file_paths: List[str]):
        """文档入库流程"""
        print("📄 正在加载文档...")
        documents = self.doc_processor.load_documents(file_paths)
        print(f"✅ 加载了 {len(documents)} 个文档")
        
        print("✂️ 正在分割文档...")
        chunks = self.doc_processor.split_documents(documents)
        print(f"✅ 分割为 {len(chunks)} 个片段")
        
        print("🗄️ 正在创建向量存储...")
        self.vector_manager.create_vector_store(chunks)
        print("✅ 向量存储创建完成")
    
    def _calculate_confidence(self, documents: List[Document], query: str) -> float:
        """计算回答置信度"""
        if not documents:
            return 0.0
        
        # 基于检索分数和文档相关性计算置信度
        query_keywords = set(query.lower().split())
        total_score = 0
        
        for doc in documents[:3]:  # 只看前3个文档
            content = doc.page_content.lower()
            matches = sum(1 for kw in query_keywords if kw in content)
            total_score += matches / len(query_keywords) if query_keywords else 0
        
        avg_score = total_score / min(3, len(documents))
        return min(avg_score * 2, 1.0)  # 归一化到0-1
    
    def query(self, question: str) -> RAGResponse:
        """
        查询接口
        
        流程：
        1. 向量检索
        2. 结果重排序
        3. 置信度评估
        4. LLM生成回答
        5. Fallback处理
        """
        try:
            # 1. 检索相关文档
            print(f"🔍 正在检索: {question}")
            retrieved_docs = self.vector_manager.similarity_search(question)
            
            if not retrieved_docs:
                return RAGResponse(
                    answer=self.fallback_handler.get_fallback_response("no_relevant_docs"),
                    status=ResponseStatus.NO_RELEVANT_DOCS,
                    sources=[],
                    confidence=0.0,
                    fallback_used=True
                )
            
            # 2. 重排序
            ranked_docs = self.reranker.rerank(question, retrieved_docs)
            
            # 3. 计算置信度
            confidence = self._calculate_confidence(ranked_docs, question)
            print(f"📊 置信度: {confidence:.2f}")
            
            # 4. 如果置信度太低，触发Fallback
            if confidence < 0.3:
                return RAGResponse(
                    answer=self.fallback_handler.get_fallback_response("no_relevant_docs"),
                    status=ResponseStatus.FALLBACK_TRIGGERED,
                    sources=[{"content": doc.page_content[:100], "source": doc.metadata.get("source", "")} 
                            for doc in ranked_docs[:3]],
                    confidence=confidence,
                    fallback_used=True
                )
            
            # 5. 构建上下文
            context = "\n\n".join([doc.page_content for doc in ranked_docs[:3]])
            
            # 6. LLM生成回答
            print("🤖 正在生成回答...")
            chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vector_manager.vector_store.as_retriever(),
                return_source_documents=True,
                chain_type_kwargs={"prompt": self.qa_prompt}
            )
            
            result = chain.invoke({"query": question})
            answer = result["result"]
            
            # 7. 检查回答质量
            if "无法确定" in answer or len(answer) < 20:
                return RAGResponse(
                    answer=self.fallback_handler.get_fallback_response("low_confidence", answer),
                    status=ResponseStatus.FALLBACK_TRIGGERED,
                    sources=[{"content": doc.page_content[:100], "source": doc.metadata.get("source", "")} 
                            for doc in ranked_docs[:3]],
                    confidence=confidence,
                    fallback_used=True
                )
            
            return RAGResponse(
                answer=answer,
                status=ResponseStatus.SUCCESS,
                sources=[{"content": doc.page_content[:100], "source": doc.metadata.get("source", "")} 
                        for doc in ranked_docs[:3]],
                confidence=confidence,
                fallback_used=False
            )
            
        except Exception as e:
            print(f"❌ 错误: {e}")
            return RAGResponse(
                answer=self.fallback_handler.get_fallback_response("llm_error"),
                status=ResponseStatus.LLM_ERROR,
                sources=[],
                confidence=0.0,
                fallback_used=True
            )


# 使用示例
def main():
    """主函数 - 演示RAG系统使用"""
    
    # 初始化系统
    rag = RAGSystem()
    
    # 示例1：文档入库
    # rag.ingest_documents(["./data/product_manual.pdf", "./data/faq.txt"])
    
    # 示例2：加载已有向量库
    rag.vector_manager.load_vector_store()
    
    # 示例3：查询测试
    test_questions = [
        "产品的退货政策是什么？",
        "如何联系客服？",
        "这个产品的价格是多少？",  # 可能触发Fallback
    ]
    
    for question in test_questions:
        print("\n" + "="*60)
        response = rag.query(question)
        print(f"\n📝 回答: {response.answer}")
        print(f"📊 状态: {response.status.value}")
        print(f"📈 置信度: {response.confidence:.2f}")
        print(f"🔄 Fallback: {'是' if response.fallback_used else '否'}")
        print(f"📚 来源: {len(response.sources)} 个文档")


if __name__ == "__main__":
    main()
