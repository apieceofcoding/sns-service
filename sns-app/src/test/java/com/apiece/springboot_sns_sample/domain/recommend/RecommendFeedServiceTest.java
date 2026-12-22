package com.apiece.springboot_sns_sample.domain.recommend;

import com.apiece.springboot_sns_sample.domain.post.Post;
import com.apiece.springboot_sns_sample.domain.post.PostRepository;
import com.apiece.springboot_sns_sample.domain.user.User;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.web.client.ResourceAccessException;

import java.util.List;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class RecommendFeedServiceTest {

    private final RecommendFeedClient recommendFeedClient = mock(RecommendFeedClient.class);
    private final PostRepository postRepository = mock(PostRepository.class);
    private final RecommendFeedService recommendFeedService = new RecommendFeedService(recommendFeedClient, postRepository);

    @Test
    void keepsRecommendedOrderAndSkipsDeletedPosts() {
        when(recommendFeedClient.get(7)).thenReturn(new RecommendFeedClient.Feed(true, List.of(3L, 1L, 2L)));
        Post one = post(1), three = post(3);
        when(postRepository.findAllByIdInAndDeletedAtIsNull(List.of(3L, 1L, 2L))).thenReturn(List.of(one, three));
        assertThat(recommendFeedService.get(7)).containsExactly(three, one);
    }

    @Test
    void missingFeedIsEmpty() {
        when(recommendFeedClient.get(7)).thenReturn(new RecommendFeedClient.Feed(false, List.of()));
        assertThat(recommendFeedService.get(7)).isEmpty();
        verifyNoInteractions(postRepository);
    }

    @Test
    void latestPostsAreServedWhenRecommendApiIsDown() {
        when(recommendFeedClient.get(7)).thenThrow(new ResourceAccessException("connection refused"));
        Post latest = post(9);
        when(postRepository.findTop30ByParentIdIsNullAndRepostIdIsNullAndDeletedAtIsNullOrderByCreatedAtDesc())
                .thenReturn(List.of(latest));
        assertThat(recommendFeedService.get(7)).containsExactly(latest);
    }

    private Post post(long id) {
        Post post = Post.create("post", User.create("author", ""), List.of());
        ReflectionTestUtils.setField(post, "id", id);
        return post;
    }
}
