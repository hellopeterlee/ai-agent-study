// eslint-disable-next-line @typescript-eslint/no-require-imports
const blogPluginExports = require('@docusaurus/plugin-content-blog')
const { default: blogPlugin } = blogPluginExports

function getLangChainLessonNumber(post) {
  const permalink = post.metadata.permalink || ''
  const match = permalink.match(/\/blog\/langchain\/lesson-(\d+)-/)
  return match ? Number(match[1]) : null
}

function compareBlogPosts(a, b) {
  const stickyDifference = (b.metadata.frontMatter.sticky || 0) - (a.metadata.frontMatter.sticky || 0)
  if (stickyDifference !== 0) {
    return stickyDifference
  }

  const aLesson = getLangChainLessonNumber(a)
  const bLesson = getLangChainLessonNumber(b)

  // LangChain 教程是一个连续课程，始终按 01、02、03……的学习顺序排列。
  if (aLesson !== null && bLesson !== null) {
    return aLesson - bLesson
  }
  if (aLesson !== null) {
    return -1
  }
  if (bLesson !== null) {
    return 1
  }

  // 其他文章继续保持博客原有的时间顺序。
  return new Date(b.metadata.date).getTime() - new Date(a.metadata.date).getTime()
}

async function blogPluginEnhanced(context, options) {
  const blogPluginInstance = await blogPlugin(context, options)
  const { postsPerPage } = options

  return {
    ...blogPluginInstance,
    async contentLoaded({ content, allContent, actions }) {
      // 先处理 sticky，再保证 LangChain 系列按学习顺序排列。
      content.blogPosts.sort(compareBlogPosts)

      // Group posts by postsPerPage
      const groupedPosts = Array.from({ length: Math.ceil(content.blogPosts.length / postsPerPage) }, (_, i) => ({
        items: content.blogPosts.slice(i * postsPerPage, (i + 1) * postsPerPage).map(post => post.id),
      }))

      // Update paginated blog list
      content.blogListPaginated.forEach((page, i) => {
        page.items = groupedPosts[i] ? groupedPosts[i].items : []
      })

      // Create default plugin pages
      await blogPluginInstance.contentLoaded({ content, allContent, actions })

      // Create your additional pages
      const { blogTags } = content
      const { setGlobalData } = actions

      setGlobalData({
        posts: content.blogPosts.slice(0, 10), // Only store 10 posts
        postNum: content.blogPosts.length,
        tagNum: Object.keys(blogTags).length,
      })
    },
  }
}

module.exports = Object.assign({}, blogPluginExports, {
  default: blogPluginEnhanced,
})
