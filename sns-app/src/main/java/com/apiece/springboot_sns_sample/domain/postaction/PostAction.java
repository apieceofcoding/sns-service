package com.apiece.springboot_sns_sample.domain.postaction;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.Instant;

@Entity
@Table(
        name = "post_actions",
        uniqueConstraints = @UniqueConstraint(name = "post_actions_once", columnNames = {"user_id", "post_id", "action"}),
        indexes = @Index(name = "post_actions_sync", columnList = "recorded_at, id")
)
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class PostAction {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @Column(name = "post_id", nullable = false)
    private Long postId;

    @Column(nullable = false, length = 20)
    private String action;

    @Column(name = "created_at", nullable = false, insertable = false, updatable = false, columnDefinition = "timestamptz default now()")
    private Instant createdAt;

    @Column(name = "recorded_at", nullable = false, insertable = false, updatable = false, columnDefinition = "timestamptz default now()")
    private Instant recordedAt;

    public static PostAction create(Long userId, Long postId, PostActionType type) {
        PostAction postAction = new PostAction();
        postAction.userId = userId;
        postAction.postId = postId;
        postAction.action = type.name().toLowerCase();
        return postAction;
    }
}
