#!/usr/bin/env python3
"""
测试Tavily API的脚本
用于验证API密钥是否正确配置以及API是否正常工作
"""

import os
from tavily import TavilyClient

def test_tavily_api():
    """测试Tavily API连接和搜索功能"""
    
    # 1. 检查环境变量
    print("=" * 60)
    print("步骤1: 检查API密钥配置")
    print("=" * 60)
    
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        print("❌ 错误: 未找到TAVILY_API_KEY环境变量")
        print("\n请设置环境变量:")
        print("  export TAVILY_API_KEY='your-api-key-here'")
        return False
    
    print(f"✅ 找到API密钥: {api_key[:10]}...{api_key[-10:]}")
    
    # 2. 尝试初始化客户端
    print("\n" + "=" * 60)
    print("步骤2: 初始化Tavily客户端")
    print("=" * 60)
    
    try:
        tavily = TavilyClient(api_key=api_key)
        print("✅ 客户端初始化成功")
    except Exception as e:
        print(f"❌ 客户端初始化失败: {e}")
        return False
    
    # 3. 测试简单搜索
    print("\n" + "=" * 60)
    print("步骤3: 测试简单搜索")
    print("=" * 60)
    
    test_query = "北京旅游景点"
    print(f"搜索查询: {test_query}")
    
    try:
        response = tavily.search(
            query=test_query,
            search_depth="basic",
            include_answer=True
        )
        print("✅ API调用成功")
        
        # 显示结果
        print("\n" + "-" * 60)
        print("搜索结果:")
        print("-" * 60)
        
        if response.get("answer"):
            print("\n📝 综合回答:")
            print(response["answer"])
        
        if response.get("results"):
            print(f"\n📚 找到 {len(response['results'])} 个结果:")
            for i, result in enumerate(response['results'][:3], 1):  # 只显示前3个
                print(f"\n{i}. {result.get('title', 'N/A')}")
                print(f"   URL: {result.get('url', 'N/A')}")
                content = result.get('content', '')[:200]  # 只显示前200字符
                print(f"   内容: {content}...")
        
        return True
        
    except Exception as e:
        print(f"❌ API调用失败: {e}")
        print(f"\n错误类型: {type(e).__name__}")
        
        # 提供调试信息
        if "Unauthorized" in str(e) or "401" in str(e):
            print("\n💡 提示: API密钥可能无效或已过期")
            print("   请检查:")
            print("   1. API密钥是否正确")
            print("   2. API密钥是否已激活")
            print("   3. 账户是否有足够的配额")
        elif "403" in str(e):
            print("\n💡 提示: API密钥可能没有访问权限")
        elif "429" in str(e):
            print("\n💡 提示: API调用频率过高，请稍后再试")
        
        return False

def test_with_direct_key():
    """使用代码中的API密钥直接测试"""
    print("\n" + "=" * 60)
    print("使用代码中的API密钥测试")
    print("=" * 60)
    
    # 从代码中获取的API密钥
    direct_key = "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"
    print(f"使用密钥: {direct_key[:10]}...{direct_key[-10:]}")
    
    try:
        tavily = TavilyClient(api_key=direct_key)
        response = tavily.search(
            query="北京天气",
            search_depth="basic",
            include_answer=False
        )
        print("✅ 直接使用密钥测试成功")
        print(f"找到 {len(response.get('results', []))} 个结果")
        return True
    except Exception as e:
        print(f"❌ 直接使用密钥测试失败: {e}")
        return False

if __name__ == "__main__":
    print("\n🔍 Tavily API 测试工具\n")
    
    # 测试1: 使用环境变量
    success1 = test_tavily_api()
    
    # 测试2: 使用直接密钥
    success2 = test_with_direct_key()
    
    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    if success1 or success2:
        print("✅ 至少一种方式测试成功")
    else:
        print("❌ 所有测试都失败")
        print("\n建议:")
        print("1. 检查API密钥是否正确")
        print("2. 访问 https://tavily.com 确认账户状态")
        print("3. 检查网络连接")
        print("4. 查看Tavily API文档获取最新信息")

