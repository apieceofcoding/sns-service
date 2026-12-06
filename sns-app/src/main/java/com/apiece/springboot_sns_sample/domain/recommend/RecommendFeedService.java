package com.apiece.springboot_sns_sample.domain.recommend;

import com.apiece.springboot_sns_sample.domain.post.Post;
import com.apiece.springboot_sns_sample.domain.post.PostRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientException;

import java.util.List;
import java.util.Objects;
import java.util.function.Function;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class RecommendFeedService {

    private final RecommendFeedClient recommendFeedClient;
    private final PostRepository postRepository;

    public List<Post> get(long userId) {
        RecommendFeedClient.Feed feed;
        try {
            feed = recommendFeedClient.get(userId);
        } catch (RestClientException e) {
            log.warn("Recommend API unavailable: {}", e.getClass().getSimpleName());
            return postRepository.findTop30ByParentIdIsNullAndRepostIdIsNullAndDeletedAtIsNullOrderByCreatedAtDesc();
        }
        if (!feed.ready()) return List.of();
        var byId = postRepository.findAllByIdInAndDeletedAtIsNull(feed.postIds()).stream()
                .collect(Collectors.toMap(Post::getId, Function.identity()));
        return feed.postIds().stream().map(byId::get).filter(Objects::nonNull).toList();
    }
}
